"""M01.2 alternate instrument. The parent configures each private server."""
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

HERE = Path(__file__).resolve()
HINTS = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}


def measure(directory):
    if os.ttyname(0) != os.ttyname(1):
        raise RuntimeError("Expected a paired PTY")
    # [LAW:no-ambient-temporal-coupling] No query can precede the parent's readback.
    subprocess.run(["tmux", "wait-for", "configured"], check=True, timeout=5)
    request = bytes.fromhex("1b 5d 31 31 3b 3f 07")
    before = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        started = time.monotonic_ns()
        if os.write(1, request) != len(request):
            raise RuntimeError("Incomplete request write")
        data = bytearray()
        deadline = started + 150_000_000
        while (remaining := deadline - time.monotonic_ns()) > 0:
            if not select.select([0], [], [], remaining / 1e9)[0]:
                break
            chunk = os.read(0, 4097 - len(data))
            if not chunk:
                raise RuntimeError("PTY closed")
            data.extend(chunk)
            if len(data) > 4096:
                raise RuntimeError("Input exceeded 4096 bytes")
        elapsed = time.monotonic_ns() - started
    finally:
        termios.tcsetattr(0, termios.TCSAFLUSH, before)
    if termios.tcgetattr(0) != before or elapsed < 150_000_000:
        raise RuntimeError("Invalid restoration or observation window")
    result = dict(term=os.environ["TERM"], request_hex=request.hex(), reply_hex=data.hex(),
                  restored=True, elapsed_ms=elapsed / 1e6)
    (directory / "pending").write_text(json.dumps(result))
    (directory / "pending").rename(directory / "observation")


def run_case(style, directory):
    # [LAW:effects-at-boundaries] The controller talks only to this server.
    server = ["tmux", "-S", str(directory / "s"), "-f", "/dev/null"]
    env = {"PATH": os.environ["PATH"], **HINTS}

    def command(*args):
        return subprocess.run([*server, *args], env=env, text=True, check=True,
                              capture_output=True, timeout=5).stdout.strip()

    def readback(option):
        return command("show-options", "-wv", option) or command("show-options", "-wgv", option)

    command("new-session", "-d", "-s", "probe", sys.executable, "-I", str(HERE), "--pane", str(directory))
    try:
        for name in ("window-style", "window-active-style"):
            if style != "default":
                command("set-option", "-w", name, style)
            if readback(name) != style:
                raise RuntimeError(f"Unexpected {name}")
        clients = command("display-message", "-p", "#{session_attached}")
        version = command("display-message", "-p", "#{version}")
        if clients != "0" or not version:
            raise RuntimeError("Unexpected tmux server state")
        command("wait-for", "-S", "configured")
        deadline = time.monotonic() + 5
        while not (directory / "observation").exists():
            if time.monotonic() >= deadline:
                raise TimeoutError("Pane did not publish a complete observation")
            time.sleep(0.01)
        result = json.loads((directory / "observation").read_text())
        return dict(tmux=version, window_style=style, window_active_style=style,
                    attached=int(clients), **result)
    finally:
        subprocess.run([*server, "kill-session", "-t", "probe"], env=env, capture_output=True, timeout=5)


def capture():
    record = dict(question="Q01.2", method="M01.2", hints=HINTS, window_ms=150,
                  captured_utc=datetime.now(timezone.utc).isoformat(),
                  system=platform.system(), release=platform.release(), machine=platform.machine(),
                  macos=platform.mac_ver()[0], python=platform.python_version(),
                  recorder_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest())
    for key, style in (("control", "default"), ("configured", "bg=#123456"), ("alternate", "bg=#abcdef")):
        with tempfile.TemporaryDirectory(dir=".") as temp:
            record[key] = run_case(style, Path(temp).resolve())
    return record


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--pane":
        measure(Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        print(json.dumps(capture(), indent=2))
    else:
        raise SystemExit("Usage: python3 -I research/replicate.py")
