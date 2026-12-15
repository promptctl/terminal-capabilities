"""Read observed coordinates literally, including the pending wrap column."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
from observe import children, require
from colour.read import reply


def position(probe, stimulus):
    raw = reply(probe, stimulus.encode() + b"\x1b[6n")
    if not raw:
        return None
    match = re.fullmatch(rb"\x1b\[([1-9]\d*);([1-9]\d*)R", raw)
    require(match, "ambiguous position")
    return list(map(int, match.groups()))


def read(record):
    results = {}
    for route, row in children(record):
        for key in ("start", "end"):
            require(position(row[key], "\x1b[3;7H") == [3, 7], "cursor control")
        mode = reply(row["mode"], b"\x1b[?2027$p")
        require(not mode or re.fullmatch(rb"\x1b\[\?2027;[0-4]\$y", mode), "wrong mode")
        results[route] = {}
        subjects = ("x", "e\u0301", "·", "中", "❤\ufe0e", "❤\ufe0f", "🇺🇸", "👩‍💻")
        require(len(row["samples"]) == 2 * len(subjects), "incomplete")
        for i, pair in enumerate(row["samples"]):
            edge, value = (1 if i < len(subjects) else 80), subjects[i % len(subjects)]
            start = position(pair["sample"], f"\x1b[5;{edge}H{value}")
            after = position(pair["sentinel"], "Y")
            results[route].setdefault(value, []).append([start, after])
        require(results[route]["x"][0] == [[5, 2], [5, 3]], "ASCII")
    return results


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
