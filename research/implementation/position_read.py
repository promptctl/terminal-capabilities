"""Decode scoped cursor reports without assuming how wrap or origin behave."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
from observe import children, require
from colour.read import reply


def read(record):
    result = {}
    for route, row in children(record):
        for key, prefix in (("warmup", b""), ("reset", b"\x1b[?6l\x1b[r")):
            require(reply(row[key], prefix + b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", key)
        moves = (b"\x1b[4;8r\x1b[5;7H", b"\x1b[?6h\x1b[2;7H",
                 b"\x1b[?6l\x1b[5;80HX", b"Y", b"\x1b[8;80HX", b"Y")
        require(len(row["steps"]) == len(moves), "missing step")
        coordinates = result[route] = []
        for step, move in zip(row["steps"], moves):
            raw = reply(step, move + b"\x1b[6n")
            match = re.fullmatch(rb"\x1b\[([1-9]\d*);([1-9]\d*)R", raw)
            require(match or not raw, "ambiguous response")
            coordinates.append([int(match[1]), int(match[2])] if match else None)
    return result


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
