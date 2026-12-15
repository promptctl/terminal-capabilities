"""Private raw-PTY writer for the C3.5 mouse comparison."""
import argparse
import json
import os
import re
import select
import signal
import sys
import termios
import time
import tty

MODES = (1000, 1002, 1003, 1006, 1016)
REPORT = re.compile(rb"\x1b\[\?(\d+);([0-4])\$y")
BOUNDARY, STOP = 31, 30


def emit(data):
    if os.write(1, data) != len(data):
        raise RuntimeError("short terminal write")


def size():
    return list(os.get_terminal_size(0))


def query(mode):
    started = time.monotonic_ns()
    emit(f"\x1b[?{mode}$p".encode())
    end = time.monotonic() + .18
    received = bytearray()
    while time.monotonic() < end:
        ready, _, _ = select.select([0], [], [], max(0, end - time.monotonic()))
        if not ready:
            break
        chunk = os.read(0, 1024)
        received.extend(chunk)
        match = REPORT.search(received)
        if match and int(match.group(1)) == mode:
            return {"mode": mode, "status": int(match.group(2)), "reply_hex": received.hex(),
                    "elapsed_ns": time.monotonic_ns() - started}
    return {"mode": mode, "status": None, "reply_hex": received.hex(),
            "elapsed_ns": time.monotonic_ns() - started}


def run(record_path, selected, mouse_option):
    original = termios.tcgetattr(0)
    record = {"route": "direct" if mouse_option == "none" else "pane", "mouse_option": mouse_option,
              "size_before": size(), "queries_before": [], "queries_after_set": [],
              "segments": [], "cleanup": [], "mode_writes": [], "unexpected": []}
    changed = []
    active = bytearray()
    stopped = False

    def mode_write(mode, action):
        final = "h" if action == "enable" else "l"
        data = f"\x1b[?{mode}{final}".encode()
        row = {"mode": mode, "action": action, "hex": data.hex(), "written": 0, "complete": False}
        record["mode_writes"].append(row)
        count = os.write(1, data)
        row["written"] = count
        row["complete"] = count == len(data)
        if count != len(data):
            raise RuntimeError("short mode " + action + " write")

    tty.setraw(0, termios.TCSANOW)
    signal.signal(signal.SIGWINCH, lambda *_: record.update(size_signal=size()))
    try:
        record["queries_before"] = [query(mode) for mode in MODES]
        before = {row["mode"]: row["status"] for row in record["queries_before"]}
        for mode in selected:
            if before.get(mode) == 2:
                changed.append(mode)
                mode_write(mode, "enable")
        record["queries_after_set"] = [query(mode) for mode in MODES]
        emit(b"\x1b[0m\x1b[H\x1b[2JREADY\r\n")
        part = bytearray()
        index = 0
        while not stopped:
            incoming = os.read(0, 4096)
            if not incoming:
                break
            for byte in incoming:
                if byte == BOUNDARY:
                    index += 1
                    record["segments"].append({"index": index, "input_hex": part.hex(), "size": size()})
                    part.clear()
                    emit(f"\r\nACK{index:02d}\r\n".encode())
                elif byte == STOP:
                    if part:
                        record["segments"].append({"index": "final", "input_hex": part.hex(), "size": size()})
                        part.clear()
                    stopped = True
                    break
                else:
                    part.append(byte)
    finally:
        restored = {row["mode"] for row in record["mode_writes"] if row["action"] == "restore" and row["complete"]}
        for mode in reversed(changed):
            if mode not in restored:
                try:
                    mode_write(mode, "restore")
                except (OSError, RuntimeError):
                    record["restore_error"] = True
        try:
            record["cleanup"] = [query(mode) for mode in MODES]
            record["size_after"] = size()
            emit(b"\r\nDONE\r\n")
        except (OSError, RuntimeError):
            record["cleanup_error"] = True
        termios.tcsetattr(0, termios.TCSAFLUSH, original)
        record["restored"] = termios.tcgetattr(0) == original
        record["exit_ns"] = time.monotonic_ns()
        with open(record_path, "w", encoding="utf-8") as output:
            json.dump(record, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", required=True)
    parser.add_argument("--modes", required=True)
    parser.add_argument("--mouse-option", choices=("none", "off", "on"), required=True)
    args = parser.parse_args()
    run(args.record, [int(value) for value in args.modes.split(",") if value], args.mouse_option)
