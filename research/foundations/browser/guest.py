"""Private, fixed-purpose foreground child. Never save unrecognised input."""
import json
import os
from pathlib import Path
import re
import select
import sys
import termios
import time
import tty
import struct
import fcntl


def snapshot():
    size = fcntl.ioctl(1, termios.TIOCGWINSZ, bytes(8))
    rows, cols, width, height = struct.unpack("HHHH", size)
    return [cols, rows, width, height]


def save(data):
    path = root / "guest.json"
    scratch = path.with_suffix(".tmp")
    scratch.write_text(json.dumps(data))
    scratch.replace(path)


root = Path(sys.argv[1])
initial = termios.tcgetattr(0)
result = dict(tty=[os.isatty(i) for i in range(3)], foreground=os.getpgrp() == os.tcgetpgrp(0),
              term=os.environ.get("TERM"), sizes=[])
try:
    tty.setraw(0)
    frame = b"\x1b[2J\x1b[H[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\] HOST-CONTROL"
    os.write(1, frame + b"\x1b[48;2;16;197;55m        \x1b[0m")
    start = time.monotonic_ns()
    while (time.monotonic_ns() - start) < 30_000_000_000:
        if (root / "end").exists():
            break
        if (root / "query").exists() and "reply" not in result:
            request = time.monotonic_ns()
            os.write(1, b"\x1b[3;7H\x1b[6n")
            raw = b""
            while (left := 500_000_000 - (time.monotonic_ns() - request)) > 0:
                if not select.select([0], [], [], left / 1e9)[0]:
                    break
                raw += os.read(0, 128)
                if len(raw) > 512:
                    raise RuntimeError("unexpected input")
            result["reply"] = raw.hex() if re.fullmatch(rb"(?:\x1b\[\d+;\d+R)*", raw) else "excluded"
            result["observed_ns"] = time.monotonic_ns() - request
            save(result)
        current = snapshot()
        if not result["sizes"] or current != result["sizes"][-1][1]:
            result["sizes"].append([time.monotonic_ns() - start, current])
            save(result)
        time.sleep(.025)
finally:
    termios.tcsetattr(0, termios.TCSAFLUSH, initial)
    result["restored"] = termios.tcgetattr(0) == initial
    save(result)
