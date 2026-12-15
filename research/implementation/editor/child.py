"""Synthetic foreground child for M13.7. Retain only anticipated input."""
import json
import os
from pathlib import Path
import re
import select
import sys
import termios
import time
import tty

HOME = Path(sys.argv[1])
ROW = (b"\x1b[H[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\] HOST-CONTROL"
       b"\x1b[48;2;16;197;55m        \x1b[0m\x1b[2;1H[there] PROVIDER")
QUERY = b"\x1b[3;7H\x1b[6n"


def publish(data):
    temporary = HOME / "sample.tmp"
    temporary.write_text(json.dumps(data))
    temporary.replace(HOME / "sample.json")


def grid():
    return list(os.get_terminal_size(1))


def wait(signal):
    # [LAW:no-ambient-temporal-coupling] A screenshot and a size change have independent barriers.
    deadline = time.monotonic() + 40
    while not (HOME / signal).exists():
        if (HOME / "end").exists() or time.monotonic() >= deadline:
            raise InterruptedError
        time.sleep(.03)


def sample():
    size = grid()
    start = time.monotonic_ns()
    sent = os.write(1, QUERY)
    raw = b""
    while (left := 500_000_000 - (time.monotonic_ns() - start)) > 0:
        if not select.select([0], [], [], left / 1e9)[0]:
            break
        raw += os.read(0, 128)
        if len(raw) > 512:
            break
    observed = raw.hex() if re.fullmatch(rb"(?:\x1b\[\d+;\d+R)*", raw) else "excluded"
    return dict(grid=size, final=grid(), reply=observed, elapsed_ns=time.monotonic_ns() - start,
                sent=sent, foreground=os.getpgrp() == os.tcgetpgrp(0))


initial = termios.tcgetattr(0)
# [LAW:effects-at-boundaries] The private rendezvous holds the PID only until matching.
record = dict(pid=os.getpid(), tty=[os.isatty(i) for i in range(3)], term=os.getenv("TERM"),
              foreground=os.tcgetpgrp(0) == os.getpgrp(), paired=os.ttyname(0) == os.ttyname(1),
              row=ROW.hex(), query=QUERY.hex(), sizes=[])
try:
    tty.setraw(0)
    os.write(1, b"\x1b[2J\x1b[H")
    publish(record)
    wait("paint")
    record["write"] = os.write(1, ROW)
    for phase in ("first", "second"):
        wait(phase)
        record["sizes"].append(sample())
        publish(record)
    wait("end")
except InterruptedError:
    record["interrupted"] = not (HOME / "end").exists()
finally:
    termios.tcsetattr(0, termios.TCSAFLUSH, initial)
    record["restored"] = termios.tcgetattr(0) == initial
    publish(record)
