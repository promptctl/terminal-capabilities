"""M01.1 — collect a pair of detached tmux OSC 11 observations on POSIX."""
import hashlib
import json
import os
import platform
import select
import subprocess
import sys
import tempfile
import termios
import time
import tty
from datetime import datetime, timezone
from pathlib import Path

REQUEST = b"\x1b]11;?\x07"
WINDOW_MS = 150
HINTS = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}


def observe(socket, style):
    if os.ttyname(0) != os.ttyname(1):
        raise RuntimeError("Unpaired input and output")

    def tmux(*args):
        return subprocess.run(["tmux", "-S", str(socket), *args], check=True,
                              capture_output=True, text=True, timeout=2).stdout.strip()

    if style != "default":
        for option in ("window-style", "window-active-style"):
            tmux("set-option", "-w", option, style)
    state = tmux("display-message", "-p",
                 "#{session_attached}|#{window-style}|#{window-active-style}|#{version}")
    clients, normal, active, version = state.split("|")
    if clients != "0" or normal != style or active != style or not version:
        raise RuntimeError(f"Unexpected tmux configuration: {state}")

    before = termios.tcgetattr(0)
    reply = bytearray()
    try:
        tty.setraw(0)
        start = time.monotonic()
        if os.write(1, REQUEST) != len(REQUEST):
            raise RuntimeError("Incomplete OSC 11 request")
        deadline = start + WINDOW_MS / 1000
        while time.monotonic() < deadline:
            if not select.select([0], [], [], max(0, deadline - time.monotonic()))[0]:
                break
            part = os.read(0, 1024)
            if not part or len(reply) + len(part) > 4096:
                raise RuntimeError("Closed pane or excessive reply")
            reply.extend(part)
        elapsed = (time.monotonic() - start) * 1000
    finally:
        # [LAW:effects-at-boundaries] Only this disposable PTY may discard late input.
        termios.tcsetattr(0, termios.TCSAFLUSH, before)
    if termios.tcgetattr(0) != before:
        raise RuntimeError("Could not restore input mode")
    return dict(tmux=version, attached=int(clients), window_style=normal,
                window_active_style=active, term=os.environ["TERM"], restored=True,
                request_hex=REQUEST.hex(), reply_hex=reply.hex(), elapsed_ms=round(elapsed, 3))


def capture(style):
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        base = Path(folder)
        # [LAW:no-ambient-temporal-coupling] The child publishes only after restoration.
        subprocess.run(["tmux", "-S", str(base / "socket"), "-f", "/dev/null",
                        "new-session", "-d", sys.executable, "-I", str(Path(__file__).resolve()),
                        str(base), style], check=True, timeout=5,
                       env={"PATH": os.environ["PATH"], **HINTS})
        deadline = time.monotonic() + 10
        while not (base / "result").exists():
            if time.monotonic() >= deadline:
                raise TimeoutError("Detached pane did not finish")
            time.sleep(0.02)
        data = json.loads((base / "result").read_text())
        if "error" in data:
            raise RuntimeError(data["error"])
        return data


def main():
    if len(sys.argv) == 1:
        record = dict(question="Q01.1", method="M01.1",
                      captured_utc=datetime.now(timezone.utc).isoformat(),
                      recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      system=platform.system(), release=platform.release(),
                      macos=platform.mac_ver()[0], machine=platform.machine(),
                      python=platform.python_version(), hints=HINTS, window_ms=WINDOW_MS,
                      control=capture("default"), configured=capture("bg=#123456"))
        print(json.dumps(record, indent=2))
        return

    if len(sys.argv) != 3 or sys.argv[2] not in ("default", "bg=#123456"):
        raise SystemExit("Usage: python3 research/capture.py")
    directory, style = sys.argv[1:]
    folder = Path(directory)
    # [LAW:effects-at-boundaries] The detached child must be on the requested private socket.
    socket = folder / "socket"
    if os.environ.get("TMUX", "").split(",")[0] != str(socket):
        raise SystemExit("Wrong tmux socket")
    try:
        data = observe(socket, style)
    except Exception as error:
        data = {"error": str(error)}
    temp = folder / "pending"
    with temp.open("x") as stream:
        json.dump(data, stream)
    os.link(temp, folder / "result")


if __name__ == "__main__":
    main()
