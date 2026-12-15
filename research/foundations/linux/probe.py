"""Collect bounded terminal observations from a private synthetic session."""
import argparse
import hashlib
import json
import os
import platform
import re
import select
import signal
import sys
import termios
import time
import tty
from datetime import datetime, timezone
from pathlib import Path


QUESTION = "Q13.1"
METHOD = "M13.2"
MAX_REPLY = 4096
QUERY_WINDOW_NS = 250_000_000
QUERIES = (
    ("cursor_position", b"\x1b[6n"),
    ("device_attributes", b"\x1b[c"),
    ("terminal_version", b"\x1b[>q"),
    ("foreground_color", b"\x1b]10;?\x1b\\"),
    ("background_color", b"\x1b]11;?\x1b\\"),
    ("unknown_private", b"\x1b]999;C8-control\x1b\\"),
)
MARKERS = ("TERM_PROGRAM", "VTE_VERSION", "COLORTERM", "WT_SESSION",
           "WSL_DISTRO_NAME", "TMUX", "STY")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def category_tty(fd):
    try:
        name = os.ttyname(fd)
    except OSError:
        return "unavailable"
    if name.startswith("/dev/pts/"):
        return "pts"
    if re.fullmatch(r"/dev/tty[0-9]+", name):
        return "virtual-console-or-tty"
    if name == "/dev/tty":
        return "controlling-tty"
    return "other-tty"


def dimensions(fd):
    try:
        import fcntl
        import struct
        import array

        value = array.array("H", [0, 0, 0, 0])
        fcntl.ioctl(fd, termios.TIOCGWINSZ, value, True)
        rows, columns, _, _ = value
        return {"rows": rows, "columns": columns}
    except (AttributeError, OSError):
        return None


def termios_summary(fd):
    try:
        value = termios.tcgetattr(fd)
    except (OSError, termios.error):
        return None
    def control(index):
        # tcgetattr exposes these as single bytes in canonical mode and ints in raw mode.
        item = value[6][index]
        return item if isinstance(item, int) else ord(item)

    lflag = value[3]
    return {
        "icanon": bool(lflag & termios.ICANON),
        "echo": bool(lflag & termios.ECHO),
        "isig": bool(lflag & termios.ISIG),
        "vmin": control(termios.VMIN),
        "vtime": control(termios.VTIME),
    }


def os_release():
    values = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in ("ID", "VERSION_ID", "PRETTY_NAME"):
                values[key.lower()] = value.strip().strip('"')
    except OSError:
        pass
    return values


def read_window(fd, deadline_ns):
    chunks = bytearray()
    while time.monotonic_ns() < deadline_ns:
        remaining = max(0, deadline_ns - time.monotonic_ns()) / 1_000_000_000
        ready, _, _ = select.select([fd], [], [], remaining)
        if not ready:
            break
        block = os.read(fd, min(1024, MAX_REPLY - len(chunks)))
        if not block:
            break
        chunks.extend(block)
        if len(chunks) >= MAX_REPLY:
            break
    return bytes(chunks)


def query(fd, label, stimulus):
    started = time.monotonic_ns()
    try:
        written = os.write(fd, stimulus)
        if written != len(stimulus):
            return {"status": "invalid_control", "stimulus_hex": stimulus.hex(),
                    "response_hex": "", "elapsed_ns": time.monotonic_ns() - started,
                    "reason": "short_write"}
        response = read_window(fd, started + QUERY_WINDOW_NS)
    except (OSError, ValueError) as error:
        return {"status": "failed_setup", "stimulus_hex": stimulus.hex(),
                "response_hex": "", "elapsed_ns": time.monotonic_ns() - started,
                "reason": type(error).__name__}
    return {"status": "observed" if response else "silent",
            "stimulus_hex": stimulus.hex(), "response_hex": response.hex(),
            "elapsed_ns": time.monotonic_ns() - started}


def input_stage(fd, wait_ms, ready_file):
    if wait_ms == 0:
        return {"status": "not_attempted", "reason": "input_wait_not_requested"}
    started = time.monotonic_ns()
    try:
        os.write(sys.stdout.fileno(),
                 b"\x1b]0;C8_READY_" + os.environ.get("C8_CASE", "run").encode("ascii") +
                 b"\x07\x1b[H\x1b[2J\x1b[48;2;27;77;115m    \x1b[0m "
                 b"\x1b[48;2;250;190;70m    \x1b[0m "
                 b"\x1b[38;2;250;190;70mC8_FG\x1b[0m "
                 b"\x1b]8;;https://example.org/c8\x1b\\C8_LINK\x1b]8;;\x1b\\\r\n")
        if ready_file is not None:
            ready_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = ready_file.with_name(ready_file.name + ".tmp")
            temporary.write_text("ready\n", encoding="ascii")
            os.replace(temporary, ready_file)
        os.write(sys.stdout.fileno(), b"C8_INPUT_READY\r\n")
        sys.stdout.flush()
        response = read_window(fd, started + wait_ms * 1_000_000)
    except (OSError, ValueError) as error:
        if ready_file is not None:
            ready_file.unlink(missing_ok=True)
        return {"status": "failed_setup", "stimulus_hex": "78",
                "response_hex": "", "elapsed_ns": time.monotonic_ns() - started,
                "reason": type(error).__name__}
    status = "observed" if response == b"x" else "invalid_control" if response else "silent"
    if ready_file is not None:
        try:
            ready_file.unlink(missing_ok=True)
        except OSError:
            status = "invalid_control"
    return {"status": status, "stimulus_hex": "78", "response_hex": response.hex(),
            "elapsed_ns": time.monotonic_ns() - started,
            "reason": "unexpected_input_bytes" if response not in (b"", b"x") else
            "ready_file_cleanup_failed" if status == "invalid_control" and response in (b"", b"x") else None}


def collect(output, case, input_wait_ms, ready_file):
    tty_fd = None
    started_ns = time.monotonic_ns()
    record = {
        "evidence": "E23",
        "question": QUESTION,
        "method": METHOD,
        "schema": "promptctl-linux-probe/1",
        "case": case,
        "utc": datetime.now(timezone.utc).isoformat(),
        "collector_sha256": digest(__file__),
        "source_versions": {
            "python": platform.python_version(),
            "platform": sys.platform,
            "distro": os_release(),
            "kernel": platform.release(),
            "machine": platform.machine(),
        },
        "host_markers_present": {key: key in os.environ for key in MARKERS},
        "term": os.environ.get("TERM"),
        "fds": {},
        "fds_after": {},
        "controlling_tty": "unavailable",
        "controlling_tty_cells_before": None,
        "controlling_tty_cells_after": None,
        "elapsed_ns": None,
        "resize_observation": {"status": "not_attempted", "reason": "no_controlling_tty"},
        "termios_before": None,
        "termios_after": None,
        "termios_restored": None,
        "queries": {},
        "ordinary_input": {"status": "not_attempted", "reason": "not_started"},
        "child_exit": {"status": "completed"},
        "cleanup": {"status": "not_started"},
    }
    for fd in (0, 1, 2):
        record["fds"][str(fd)] = {
            "isatty": os.isatty(fd),
            "tty_category": category_tty(fd),
            "cells": dimensions(fd) if os.isatty(fd) else None,
        }
    try:
        tty_fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
    except OSError:
        record["ordinary_input"] = {"status": "failed_setup", "reason": "no_controlling_tty"}
        record["child_exit"] = {"status": "failed_setup", "reason": "no_controlling_tty"}
        record["cleanup"] = {"status": "not_applicable"}
        return record

    record["controlling_tty"] = category_tty(tty_fd)
    record["controlling_tty_cells_before"] = dimensions(tty_fd)
    before = termios.tcgetattr(tty_fd)
    record["termios_before"] = termios_summary(tty_fd)
    queries = []
    input_result = {"status": "not_attempted", "reason": "queries_not_completed"}
    try:
        tty.setraw(tty_fd, termios.TCSANOW)
        for label, stimulus in QUERIES:
            queries.append((label, query(tty_fd, label, stimulus)))
        input_result = input_stage(tty_fd, input_wait_ms, ready_file)
    finally:
        try:
            termios.tcsetattr(tty_fd, termios.TCSANOW, before)
            after = termios.tcgetattr(tty_fd)
            record["termios_after"] = termios_summary(tty_fd)
            record["termios_restored"] = after == before
            record["cleanup"] = {"status": "completed" if after == before else "failed",
                                  "termios_restored": after == before}
        except (OSError, termios.error) as error:
            record["cleanup"] = {"status": "failed", "reason": type(error).__name__}
        record["controlling_tty_cells_after"] = dimensions(tty_fd)
        os.close(tty_fd)
    record["queries"] = dict(queries)
    record["ordinary_input"] = input_result
    for fd in (0, 1, 2):
        record["fds_after"][str(fd)] = {
            "isatty": os.isatty(fd),
            "tty_category": category_tty(fd),
            "cells": dimensions(fd) if os.isatty(fd) else None,
        }
    record["elapsed_ns"] = time.monotonic_ns() - started_ns
    before_cells = record["controlling_tty_cells_before"]
    after_cells = record["controlling_tty_cells_after"]
    if before_cells is not None and after_cells is not None:
        changed = before_cells != after_cells
        record["resize_observation"] = {
            "status": "observed" if changed else "unchanged",
            "source": "TIOCGWINSZ on controlling tty",
            "before": before_cells,
            "after": after_cells,
            "elapsed_ns": record["elapsed_ns"],
        }
    else:
        record["resize_observation"] = {
            "status": "failed_setup", "reason": "controlling_tty_size_unavailable"}
    if record["cleanup"]["status"] != "completed":
        record["child_exit"] = {"status": "cleanup_failed"}
    elif any(item["status"] == "failed_setup" for _, item in queries):
        record["child_exit"] = {"status": "partial"}
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--case", required=True,
                        help="controlled label, e.g. ubuntu24-gnome-direct")
    parser.add_argument("--input-wait-ms", type=int, default=0,
                        help="wait for the synthetic byte x after queries (0 disables it)")
    parser.add_argument("--ready-file", type=Path,
                        help="optional sentinel created while waiting for synthetic x")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,63}", args.case):
        parser.error("--case must be a short lowercase label without paths or identifiers")
    if not 0 <= args.input_wait_ms <= 30_000:
        parser.error("--input-wait-ms must be from 0 through 30000")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    os.environ["C8_CASE"] = args.case
    record = collect(args.output, args.case, args.input_wait_ms, args.ready_file)
    temporary = args.output.with_name(args.output.name + ".tmp")
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, args.output)
    return 0 if record["cleanup"]["status"] in ("completed", "not_applicable") else 1


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main())
