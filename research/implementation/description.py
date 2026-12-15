"""M07.2. Collect controlled infocmp and literal output in each writer's PTY."""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import pty
import select
import subprocess
import sys
import tempfile
import time
import tty

NAME = "pctlc11x"
FRAME = b"\x1b]8;;https://example.invalid/c1.1\x07label\x1b]8;;\x07"
SOURCE = f"""{NAME}|promptctl C1.1 synthetic description,
\tam,
\tcolors#256,
\tcup=\\E[%i%p1%d;%p2%dH,
"""
CHILD = r"""
import json, os, subprocess, sys
term = os.environ["TERM"]
lookup = subprocess.run(["infocmp", "-A", sys.argv[1], "-1", "-x", term],
                        capture_output=True, timeout=2)
# Omit the comment and diagnostics' temporary database path.
report = dict(tty=os.isatty(1), term=term, status=lookup.returncode,
              diagnostic=lookup.stderr.decode().replace(sys.argv[1], "<db>"))
print(json.dumps(report), flush=True)
for line in lookup.stdout.splitlines(keepends=True):
    if not line.startswith(b"#"):
        sys.stdout.buffer.write(line)
sys.stdout.buffer.write(bytes.fromhex(sys.argv[2]))
"""


def observe(database):
    start = time.monotonic()
    with ExitStack() as stack:
        master, slave = pty.openpty()
        for fd in (master, slave):
            stack.callback(os.close, fd)
        tty.setraw(slave)
        # [LAW:effects-at-boundaries] Only a small, fixed entry and frame traverse the PTY.
        child = subprocess.run([sys.executable, "-I", "-c", CHILD, str(database), FRAME.hex()],
                               stdin=slave, stdout=slave, stderr=subprocess.PIPE, timeout=3,
                               env=dict(PATH=os.environ["PATH"], TERM=NAME, LC_ALL="C"))
        data = bytearray()
        while len(data) < 4096 and not data.endswith(FRAME):
            remaining = 4 - (time.monotonic() - start)
            if remaining <= 0 or not select.select([master], [], [], remaining)[0]:
                break
            data.extend(os.read(master, 4096 - len(data)))
    return dict(database=database.name, child_exit=child.returncode, pty_hex=data.hex(),
                elapsed_seconds=time.monotonic() - start)


def collect():
    record = dict(method="M07.2", question="Q07.1", utc=datetime.now(timezone.utc).isoformat(),
                  host=platform.platform(), python=platform.python_version(),
                  recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  source=SOURCE, frame_hex=FRAME.hex(),
                  tools={tool: subprocess.check_output([tool, "-V"], text=True).strip()
                         for tool in ("tic", "infocmp")})
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        empty, installed = root / "empty", root / "installed"
        empty.mkdir()
        installed.mkdir()
        source = root / "entry"
        source.write_text(SOURCE)
        record["compile_exit"] = subprocess.run(["tic", "-x", "-o", installed, source], timeout=3).returncode
        record["cases"] = [observe(empty), observe(installed)]
    record["removed"] = not root.exists()
    return record


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as destination:
        print(json.dumps(collect(), indent=2), file=destination)
