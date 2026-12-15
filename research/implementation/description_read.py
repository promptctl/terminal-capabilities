"""Independently decode the M07.2 PTY transcripts without a terminal database."""
import json
from pathlib import Path
import re
import sys


def read(record):
    if record["method"] != "M07.2" or record["compile_exit"] != 0 or not record["removed"]:
        raise ValueError("installation or cleanup failed")
    frame = b"\x1b]8;;https://example.invalid/c1.1\x07label\x1b]8;;\x07"
    if bytes.fromhex(record["frame_hex"]) != frame or len(record["cases"]) != 2:
        raise ValueError("incorrect stimulus")
    for case, database in zip(record["cases"], ("empty", "installed")):
        if case["database"] != database or case["child_exit"] != 0:
            raise ValueError("writer failed")
        header, _, raw = bytes.fromhex(case["pty_hex"]).partition(b"\n")
        writer = json.loads(header)
        if not writer["tty"] or writer["term"] != "pctlc11x" or not raw.endswith(frame):
            raise ValueError("writer or frame control failed")
        entry = raw[:-len(frame)].decode()
        if database == "empty":
            if writer["status"] != 1 or entry or "pctlc11x" not in writer["diagnostic"]:
                raise ValueError("unconfirmed missing entry")
        elif writer["status"] != 0 or not entry.startswith("pctlc11x|"):
            raise ValueError("unconfirmed installed entry")
    count = re.search(r"^\s*colors#(\d+|0x[\da-fA-F]+),$", entry, re.M)
    if not count:
        raise ValueError("missing numeric colour field")
    fields = {line.strip() for line in entry.splitlines()}
    return dict(colors=int(count[1], 0), am="am," in fields,
                cursor=r"cup=\E[%i%p1%d;%p2%dH," in fields, frames=2)


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
