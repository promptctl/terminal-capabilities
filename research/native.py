"""M22.1. Launch private WezTerm GUIs and observe replies in the foreground child."""
import hashlib
import json
import os
import platform
import re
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
CLOSE = b"\x1b[?2026l"
OPEN = b"\x1b[?2026h"
CONFIG = """return {
  enable_kitty_keyboard = true,
  front_end = 'WebGpu',
  check_for_updates = false,
  exit_behavior = 'Close',
  quit_when_all_windows_are_closed = true,
  initial_cols = 80, initial_rows = 24,
  enable_tab_bar = false,
}
"""
# [LAW:effects-at-boundaries] Only these response grammars can leave the private PTY.
REPLIES = re.compile(rb"(?:\x1b\[(?:\?[0-9;]*[cu]|\?2026;[0-4]\$y|[0-9]+;[0-9]+R))*")


def emit(data):
    if os.write(1, data) != len(data):
        raise RuntimeError("Short request write")


def window(start, duration):
    """Record each actual read. A response cannot trigger the close."""
    chunks = []
    deadline = time.monotonic_ns() + duration
    while (left := deadline - time.monotonic_ns()) > 0:
        if select.select([0], [], [], left / 1e9)[0]:
            data = os.read(0, 512)
            if not data or len(chunks) >= 64:
                raise RuntimeError("Closed PTY or excessive input")
            chunks.append([time.monotonic_ns() - start, data.hex()])
    return chunks


def check_input(chunks):
    if not REPLIES.fullmatch(b"".join(bytes.fromhex(data) for _, data in chunks)):
        raise RuntimeError("Unexpected input excluded")


def exchange(probe, active):
    if select.select([0], [], [], 0)[0]:
        raise RuntimeError("Input predates exchange")
    request = (OPEN if active else CLOSE) + probe
    start = time.monotonic_ns()
    emit(request)
    written = time.monotonic_ns() - start
    early = window(start, 300_000_000)
    close = time.monotonic_ns() - start
    emit(CLOSE)
    closed = time.monotonic_ns() - start
    late = window(start, 250_000_000)
    check_input(early + late)
    return dict(request=request.hex(), written_ns=written, early=early, close_ns=close,
                closed_ns=closed, late=late, end_ns=time.monotonic_ns() - start)


def application(binary, phase):
    """Crossterm has sole input ownership until the child exits."""
    before = termios.tcgetattr(0)
    if select.select([0], [], [], 0)[0]:
        raise RuntimeError("Input predates application")
    child = subprocess.run([binary, phase], stderr=subprocess.PIPE, text=True, timeout=5, check=True)
    takeover = time.monotonic_ns()
    remaining = window(takeover, 300_000_000)
    check_input(remaining)
    values = child.stderr.strip().split(" ", 5)
    if len(values) != 6 or not re.fullmatch(r"supported|unsupported|error [A-Za-z ]+", values[-1]):
        raise RuntimeError("Invalid caller observation")
    keys = ("open_ns", "call_ns", "return_ns", "frame_ns", "close_ns")
    return dict(zip(keys, map(int, values[:5]), strict=True)) | dict(
        result=values[-1], exit=child.returncode, remaining=remaining,
        observed_ns=time.monotonic_ns() - takeover, settings_unchanged=termios.tcgetattr(0) == before)


def observe(binary, record):
    if os.ttyname(0) != os.ttyname(1) or os.tcgetpgrp(0) != os.getpgrp():
        raise RuntimeError("Expected paired foreground PTY")
    record.update(grid=list(os.get_terminal_size(0)), term=os.environ["TERM"],
                  host=os.environ["TERM_PROGRAM"], version=os.environ["TERM_PROGRAM_VERSION"],
                  foreground=True, probes={}, calls={})
    original = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        for name, probe in (("mode", b"\x1b[?2026$p"), ("cursor", b"\x1b[7;13H\x1b[6n"),
                            ("keyboard", b"\x1b[?u\x1b[c")):
            pair = record["probes"][name] = {}
            pair["reset"] = exchange(probe, False)
            pair["update"] = exchange(probe, True)
        for phase in ("before", "inside"):
            record["calls"][phase] = application(binary, phase)
    finally:
        try:
            emit(CLOSE)
        finally:
            # Only after the successor's collection. Never flush at handoff.
            termios.tcsetattr(0, termios.TCSAFLUSH, original)
            record["restored"] = termios.tcgetattr(0) == original
    if not record["restored"]:
        raise RuntimeError("Terminal restoration failed")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def launch(app, binary, row):
    gui = app / "Contents/MacOS/wezterm-gui"
    cli = gui.with_name("wezterm")
    row.update(gui_sha256=digest(gui), build=subprocess.check_output(
        [cli, "--version"], text=True, timeout=5).strip())
    with tempfile.TemporaryDirectory(dir=".") as temp:
        root = Path(temp).resolve()
        config, output = root / "fixture.lua", root / "result.json"
        config.write_text(CONFIG)
        env = dict(HOME=str(root), PATH=os.environ["PATH"], XDG_CONFIG_HOME=str(root),
                   XDG_CACHE_HOME=str(root), XDG_RUNTIME_DIR=str(root))
        command = [gui, "--config-file", config, "start", "--always-new-process",
                   "--no-auto-connect", "--cwd", root, "--", sys.executable, "-I",
                   HERE, "--child", binary, output]
        # [LAW:no-ambient-temporal-coupling] Each build gets its own GUI and watchdog.
        try:
            host = subprocess.run(command, env=env, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, timeout=25)
            row["host_exit"] = host.returncode
            host.check_returncode()
        finally:
            if output.is_file():
                row["child"] = json.loads(output.read_text())
        if "child" not in row or "failure" in row["child"]:
            raise RuntimeError("Native child failed or did not complete")


def main():
    if sys.argv[1] == "--child":
        record = {}
        try:
            observe(sys.argv[2], record)
        except BaseException as error:
            record["failure"] = type(error).__name__
            raise
        finally:
            Path(sys.argv[3]).write_text(json.dumps(record))
        return
    binary = Path(sys.argv[1]).resolve()
    record = dict(question="Q22.1", method="M22.1", utc=datetime.now(timezone.utc).isoformat(),
                  system=platform.system(), os_release=platform.mac_ver()[0], arch=platform.machine(),
                  python=platform.python_version(), recorder_sha256=digest(HERE),
                  keyboard_sha256=digest(binary), rustc=subprocess.check_output(
                      ["rustc", "--version"], text=True).strip(),
                  inputs={p: digest(HERE.parent / "keyboard" / p)
                          for p in ("Cargo.toml", "Cargo.lock", "src/main.rs")},
                  config=CONFIG, runs=[])
    try:
        for path in sys.argv[2:]:
            row = {}
            record["runs"].append(row)
            launch(Path(path).resolve(), binary, row)
    except BaseException as error:
        record["failure"] = type(error).__name__
        raise
    finally:
        print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
