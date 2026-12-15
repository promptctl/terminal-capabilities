"""Capture a private late-reply PTY handoff; never use the caller's terminal."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import pty
import select
import socket
import struct
import subprocess
import sys
import termios
import time
import tty


KEYBOARD_QUERY = b"\x1b[?u"
ATTRIBUTE_QUERY = b"\x1b[c"
FLAGS_REPLY = b"\x1b[?0u"
DA1_REPLY = b"\x1b[?1;2c"
NEXT = b"NEXT\n"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_ready(fd, timeout, limit=4096):
    deadline = time.monotonic() + timeout
    data = bytearray()
    while time.monotonic() < deadline:
        ready, _, _ = select.select([fd], [], [], max(0, deadline - time.monotonic()))
        if not ready:
            break
        part = os.read(fd, limit - len(data))
        if not part:
            break
        data.extend(part)
        if len(data) == limit:
            raise RuntimeError("PTY read exceeded capture limit")
    return bytes(data)


# Darwin marks input for reprocessing on return to canonical mode.
PENDING = getattr(termios, "PENDIN", 0)


def configured(state):
    copy = list(state)
    copy[3] &= ~PENDING
    return copy


def trial(node, echo, replies):
    master, slave = pty.openpty()
    control_parent, control_child = socket.socketpair()
    original = termios.tcgetattr(slave)
    # [LAW:effects-at-boundaries] Keep the terminal wholly private and set its grid explicitly.
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    tty.setraw(slave)
    raw = termios.tcgetattr(slave)
    env = {"TERM": "xterm-256color", "CONTROL_FD": str(control_child.fileno())}
    args = [node, "handoff.mjs", "--echo"] if echo else [node, "handoff.mjs"]
    process = subprocess.Popen(args, stdin=slave, stdout=slave,
                               stderr=subprocess.PIPE, pass_fds=(control_child.fileno(),), env=env)
    control_child.close()
    try:
        control_parent.settimeout(2)
        if control_parent.recv(1) != b"R":
            raise RuntimeError("child did not reach release barrier")
        query_bytes = read_ready(master, 0.03)
        if query_bytes != KEYBOARD_QUERY + ATTRIBUTE_QUERY:
            raise RuntimeError("wrong or incomplete query bytes")
        released = list(original)
        released[3] |= termios.ICANON
        if echo:
            released[3] |= termios.ECHO
        else:
            released[3] &= ~termios.ECHO
        termios.tcsetattr(slave, termios.TCSANOW, released)
        restored = termios.tcgetattr(slave)
        if configured(restored) != configured(released):
            raise RuntimeError("termios restoration did not read back exactly")
        rows, cols, _, _ = struct.unpack("HHHH", fcntl.ioctl(slave, termios.TIOCGWINSZ, b"\0" * 8))
        if (rows, cols) != (24, 80):
            raise RuntimeError("PTY dimensions changed")
        control_parent.sendall(b"G")
        stimulus = (FLAGS_REPLY + DA1_REPLY if replies else b"") + NEXT
        if os.write(master, stimulus) != len(stimulus):
            raise RuntimeError("short input stimulus")
        echo_bytes = read_ready(master, 0.15)
        _, stderr = process.communicate(timeout=2)
        if process.returncode != 0:
            raise RuntimeError(f"child exited {process.returncode}")
        result = {"echo": echo, "replies": replies, "queries": query_bytes.hex(),
                "stimulus": stimulus.hex(), "master": echo_bytes.hex(),
                "pending_mask": PENDING, "lflag_before": original[3], "lflag_raw": raw[3],
                "echo_mask": termios.ECHO, "canonical_mask": termios.ICANON,
                "lflag_handoff": restored[3], "rows": rows, "cols": cols,
                "child": json.loads(stderr)}
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        termios.tcsetattr(slave, termios.TCSANOW, original)
        final = termios.tcgetattr(slave)
        control_parent.close()
        os.close(master)
        os.close(slave)
    result.update(termios_restored=configured(final) == configured(original), lflag_after=final[3])
    return result


def capture(node, version, package, sha):
    return {"question": "Q06.1", "method": "M06.2",
            "utc": datetime.now(timezone.utc).isoformat(), "node": version,
            "package": package, "sha256": sha, "recorder_sha256": digest(__file__),
            "child_sha256": digest("handoff.mjs"), "platform": sys.platform, "platform_release": platform.release(),
            "trials": [trial(node, echo=True, replies=True),
                       trial(node, echo=False, replies=True),
                       trial(node, echo=True, replies=False)]}


if __name__ == "__main__":
    node, version, sha, package, destination = sys.argv[1:]
    record = capture(node, version, package, sha)
    with open(destination, "x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
