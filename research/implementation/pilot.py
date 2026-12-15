"""M06.3. The controller schedules real browser replies, never parses on the application's behalf."""
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import termios
import time
import tty

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from handoff import configured, digest, read_ready
from paste import BROWSER, line, observe, send


def run(node, browser, flags, late=False, force=False, raw_launch=False):
    with ExitStack() as stack:
        master, slave = os.openpty()
        stack.callback(os.close, master)
        stack.callback(os.close, slave)
        termios.tcsetwinsize(slave, (24, 80))
        initial = termios.tcgetattr(slave)
        def term(state):
            termios.tcsetattr(slave, termios.TCSANOW, state)

        def sample_flags():
            return termios.tcgetattr(slave)[:6]

        if raw_launch:
            tty.setraw(slave)
        stack.callback(term, initial)
        row = dict(descriptors=flags, late=late, force=force, streams=[], raw_launch=raw_launch,
                   initial=initial[:6], launch=sample_flags())
        pipes = {}
        for i, kind in enumerate(flags):
            if kind == "P":
                r, w = os.pipe()
                pipes[i] = [stack.enter_context(os.fdopen(r, "rb")), stack.enter_context(os.fdopen(w, "wb"))]
        parent, child = [stack.enter_context(s) for s in socket.socketpair()]
        parent.settimeout(5)
        descriptors = [pipes[i][int(i != 0)] if i in pipes else slave for i in range(3)]
        env = {"CONTROL_FD": str(child.fileno()), "TERM": "xterm-256color"}
        app = stack.enter_context(subprocess.Popen([node, "pilot.mjs"] + (["--force"] if force else []),
                                  env=env, stdin=descriptors[0], stdout=descriptors[1], stderr=descriptors[2],
                                  pass_fds=(child.fileno(),)))
        stack.callback(lambda: app.kill() if app.poll() is None else None)
        child.close()
        if parent.recv(1) != b"L":
            raise RuntimeError("runtime did not initialise")
        if not raw_launch:
            tty.setraw(slave)
        raw = termios.tcgetattr(slave)
        row["during"] = raw[:6]
        parent.sendall(b"R")
        if parent.recv(1) != b"S":
            raise RuntimeError("application did not issue both decisions")
        start = time.monotonic_ns()
        # [LAW:effects-at-boundaries] Observe both writers, with a fresh browser grid per receiver.
        for fd in (1, 2):
            source = pipes[fd][0].fileno() if fd in pipes else master
            data = read_ready(source, .012)
            grid = observe(browser, start=True, bytes=list(data), inspect=True)
            row["streams"].append(dict(hex=data.hex(), grid=grid))
        replies = "".join(output["grid"]["data"] for output in row["streams"]).encode()
        sink = pipes[0][1].fileno() if 0 in pipes else master
        send(sink, b"a" + (b"" if late else replies) + b"b")
        row["keys_ns"] = time.monotonic_ns() - start
        if parent.recv(1) != b"H":
            raise RuntimeError("missing owner transfer")
        row["handoff_ns"] = time.monotonic_ns() - start
        row["app_unchanged"] = raw == termios.tcgetattr(slave)
        term(initial)
        row["at_handoff"] = sample_flags()
        row["restored"] = configured(initial) == configured(termios.tcgetattr(slave))
        # [LAW:no-ambient-temporal-coupling] Only the controller knows which answer is still in flight.
        stimulus = (replies if late else b"") + b"NEXT\n"
        parent.sendall(b"G")
        send(sink, stimulus)
        row["successor"] = stimulus.hex()
        row["released_ns"] = time.monotonic_ns() - start
        with parent.makefile("rb") as handle:
            row["child"] = json.loads(handle.read(65536))
        if app.wait(timeout=3):
            raise RuntimeError("consumer failed")
        for fd in (1, 2):
            if fd in pipes:
                pipes[fd][1].close()
                row["streams"][fd-1]["tail"] = pipes[fd][0].read().hex()
        row["echo"] = read_ready(master, .03).hex()
        row["final"] = configured(initial) == configured(termios.tcgetattr(slave))
        row["at_exit"] = sample_flags()
        term(initial)
        row["cleanup"] = configured(initial) == configured(termios.tcgetattr(slave))
        return row


def capture(node, version, sha, package, path):
    with subprocess.Popen([node, str(BROWSER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as browser:
        try:
            info = line(browser.stdout)
            rows = [run(node, browser, flags, force=True) for flags in ("TTP", "TPT", "PTP", "PPP")]
            rows += [run(node, browser, "TTP"), run(node, browser, "TTP", late=True)]
            rows += [run(node, browser, flags, force=True, raw_launch=True)
                     for flags in ("TTP", "TPT", "PTP", "PPP")]
        finally:
            browser.stdin.close()
            try:
                if browser.wait(timeout=5):
                    raise RuntimeError("observer failed")
            except subprocess.TimeoutExpired:
                browser.kill()
                raise
    result = dict(utc=datetime.now(timezone.utc).isoformat(), method="M06.3", question="Q06.1",
                  system=platform.platform(), node=version, package=package, sha256=sha, term="xterm-256color",
                  python=platform.python_version(), recorder_sha256=digest(HERE), child_sha256=digest("pilot.mjs"),
                  pending_mask=getattr(termios, "PENDIN", 0), browser_exit=browser.returncode, observer_sha256=digest(BROWSER), trials=rows, **info)
    with open(path, "x") as output:
        json.dump(result, output, separators=(",", ":"))
        output.write("\n")


if __name__ == "__main__":
    capture(*sys.argv[1:])
