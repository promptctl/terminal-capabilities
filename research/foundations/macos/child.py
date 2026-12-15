"""Run inside a private macOS terminal. Retain only the known reply grammars."""
import fcntl
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import termios
import time
import tty

HERE = Path(__file__).resolve()
URL = b"https://example.org/study"
LABEL = b"\x1b]8;;" + URL + b"\x1b\\there\x1b]8;;\x1b\\"
CSI = b"\x1b["
PATCH = (CSI + b"0m" + CSI + b"H" + CSI + b"2J" +
         CSI + b"48;2;0;245;40m" + b" " * 10 + CSI + b"0m\r\n[" + LABEL + b"]" +
         b"\r\n[" + LABEL.replace(b"\x1b", b"^[") + b"]\r\nthere " + URL +
         b"\r\n" + CSI + b"4;58:2::255:0:0m     " + CSI + b"0m     " +
         CSI + b"4:3;58:2::255:0:0m     " + CSI + b"0m     END")
CHECKS = {"position": CSI + b"3;7H" + CSI + b"6n",
          "ascii": CSI + b"HA" + CSI + b"6n",
          "wide": CSI + b"H" + "界".encode() + CSI + b"6n",
          "emoji": CSI + b"H" + "🙂".encode() + CSI + b"6n",
          "initial": CSI + b"?2004$p", "sync": CSI + b"?2026$p"}
RESPONSES = re.compile(rb"(?:\x1b\[(?:\d+;\d+R|\?\d+;[0-4]\$y))*")


def output(data):
    if os.write(1, data) != len(data):
        raise RuntimeError("short write")


def wait(path, limit):
    deadline = time.monotonic() + limit
    while not path.exists():
        if time.monotonic() > deadline:
            raise TimeoutError(path.name)
        time.sleep(.02)


def query(request):
    start = time.monotonic_ns()
    output(request)
    reads = []
    while (left := 160_000_000 - (time.monotonic_ns() - start)) > 0:
        if not select.select([0], [], [], left / 1e9)[0]:
            break
        chunk = os.read(0, 512)
        if not chunk or len(reads) > 30:
            raise RuntimeError("bad input")
        reads.append([time.monotonic_ns() - start, chunk.hex()])
    if not RESPONSES.fullmatch(b"".join(bytes.fromhex(v) for _, v in reads)):
        raise RuntimeError("unrelated input excluded")
    return dict(request=request.hex(), reads=reads, end_ns=time.monotonic_ns() - start)


def measure(root, route, row):
    row.update(term=os.environ["TERM"], size=list(os.get_terminal_size()),
               foreground=os.tcgetpgrp(0) == os.getpgrp(), queries={})
    if not row["foreground"] or os.ttyname(0) != os.ttyname(1):
        raise RuntimeError("no paired foreground PTY")
    for name, request in CHECKS.items():
        row["queries"][name] = query(request)
    output(PATCH)
    if route == "direct" and (root / "wezterm.lua").is_file():
        output(b"\x1b[?1006h\x1b[?1000h")
        (root / "calibrate.ready").touch()
        raw = bytearray()
        until = time.monotonic() + 9
        try:
            while time.monotonic() < until:
                if select.select([0], [], [], .08)[0]:
                    raw.extend(os.read(0, 512))
                    if len(raw) > 1024:
                        raise RuntimeError("input limit")
                elif (root / "calibrate.observed").exists():
                    break
        finally:
            output(b"\x1b[?1000l\x1b[?1006l")
        if not re.fullmatch(rb"(?:\x1b\[<\d+;\d+;\d+[Mm])*", raw):
            raise RuntimeError("unexpected input")
        row["calibration"] = raw.hex()
    output(CSI + b"?25l")
    row["queries"]["clear_row"] = query(CSI + b"8;1H" + CSI + b"6n")
    (root / (route + ".ready")).touch()
    wait(root / (route + ".observed"), 12)
    output(CSI + b"?25h" + CSI + b"0m" + CSI + b"7;1H" + b"AFTER")
    row["queries"]["after"] = query(CHECKS["initial"])


def pane(root, binary, row):
    master, slave = os.openpty()
    termios.tcsetwinsize(slave, termios.tcgetwinsize(1))
    config = root / "tmux.conf"
    config.write_text("set -g status off\nset -as terminal-features ',*:hyperlinks:usstyle'\n")

    def session():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    private = [binary, "-S", str(root / "sock"), "-f", str(config)]
    cmd = private + ["new-session", "-s", "comparison", sys.executable, "-I", str(HERE),
                     "tmux", str(root), binary]
    env = dict(PATH="/opt/homebrew/bin:/usr/bin:/bin", HOME=str(root), TERM=os.environ["TERM"])
    if "TERMINFO" in os.environ:
        env["TERMINFO"] = os.environ["TERMINFO"]
    # [LAW:effects-at-boundaries] Retain client output. Queries run on the pane's own PTY.
    data = bytearray()
    try:
        with subprocess.Popen(cmd, env=env, stdin=slave, stdout=slave, stderr=slave, preexec_fn=session) as child:
            try:
                deadline = time.monotonic() + 17
                while time.monotonic() < deadline:
                    readable = select.select([master, 0], [], [], .08)[0]
                    if master in readable:
                        chunk = os.read(master, 32768)
                        if not chunk:
                            break
                        data.extend(chunk)
                        output(chunk)
                    if 0 in readable:
                        os.write(master, os.read(0, 4096))
                    if child.poll() is not None:
                        break
                row["client_exit"] = child.wait(.5)
            finally:
                if child.poll() is None:
                    subprocess.run(private + ["kill-session", "-t", "comparison"], env=env,
                                   capture_output=True, timeout=2)
                    child.kill()
    finally:
        os.close(slave)
        os.close(master)
    row["mouse"] = [m.decode() for m in re.findall(rb"\x1b\[\?10(?:00|02|03|06)[hl]", data)]
    start, end = data.find(b"[\x1b]8;"), data.rfind(b"END")
    if start < 0:
        start = data.find(b"[there]")
    if start >= 0 and end > start:
        row["client_frame"] = data[start:end + 3].hex()


def child(route, root, tmux):
    row = {}
    original = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        measure(root, route, row)
        if route == "direct":
            pane(root, tmux, row)
    except Exception as exc:
        row["failure"] = type(exc).__name__
        raise
    finally:
        # The two private fixtures have no subsequent input owner. Record the transition before cleanup.
        termios.tcsetattr(0, termios.TCSANOW, original)
        row["transition_lflag_delta"] = termios.tcgetattr(0)[3] ^ original[3]
        termios.tcsetattr(0, termios.TCSAFLUSH, original)
        row["restored"] = termios.tcgetattr(0) == original
        scratch = root / (route + ".tmp")
        scratch.write_text(json.dumps(row))
        scratch.replace(root / (route + ".json"))


if __name__ == "__main__":
    child(sys.argv[1], Path(sys.argv[2]), sys.argv[3])
