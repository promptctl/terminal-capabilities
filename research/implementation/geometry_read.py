"""M16.4b · Recover the occupied grid independently from each report."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

DISPLAY = Path(__file__).resolve().parents[1] / "display"
FRAME = b"\x1b[2J\x1b[999;999HX\x1b[6n\x1b[14t\x1b[16t\x1b[18t"
RESPONSE = re.compile(rb"\x1b\[(\d+);(\d+)R(?:\x1b\[4;(\d+);(\d+)t)?"
                      rb"(?:\x1b\[6;(\d+);(\d+)t)?(?:\x1b\[8;(\d+);(\d+)t)?")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sample(step, grid, writer):
    sent, widget = step["sent"], step["widget"]
    require(widget["grid"] == step["grid"] == grid and widget["scale"] == 1, "widget size")
    require(sent["controlling"] == sent["control"] == [37, 11, 0, 0]
            and sent["writer"] == sent["master"] == writer + [0, 0], "PTY sizes")
    require(sent["request"] == sent["delivered"] == FRAME.hex(), "stimulus")
    rows = widget["rows"]
    require(len(rows) == grid[1] and not any(rows[:-1]) and rows[-1] == " "*(grid[0]-1) + "X", "marker")
    marker = [len(rows[-1]), len(rows)]
    received = step["received"]["received"]
    require(received == "".join(widget["answers"]), "return path")
    report = RESPONSE.fullmatch(bytes.fromhex(received))
    require(report and int(report[1]) > 0 and int(report[2]) > 0, "cursor control")

    def pair(i):
        if report[i] and int(report[i]) and int(report[i+1]):
            return [int(report[i+1]), int(report[i])]
        return None

    cursor, pixels, cell, cells = map(pair, (1, 3, 5, 7))
    product = [n*p for n, p in zip(marker, cell)] if cell else None
    return dict(writer=writer, marker=marker, cursor=cursor, pixels=pixels, cell=cell, cells=cells,
                grid_matches=None if cells is None else cells == marker,
                css_matches=None if pixels is None else pixels == widget["css"],
                product_matches=None if not (pixels and cell) else product == pixels)


def read(record):
    cleanup = record["cleanup"]
    require(record["disposed"] and record["disconnected"] and not record["errors"] and record["exit"] == 0
            and cleanup["closed"] and cleanup["restored"] and cleanup["before"] == cleanup["after"], "cleanup")
    require(record["question"] == "Q16.1" and record["method"] == "M16.4b" and record["engine"] == "6.0.0"
            and all(record["options"][k] for k in ("getWinSizePixels", "getCellSizePixels", "getWinSizeChars")),
            "observer")
    for name in ("geometry.py", "geometry.mjs", "package-lock.json"):
        require(record["digests"][name] == sha256((DISPLAY / name).read_bytes()).hexdigest(), "instrument")
    session, steps = record["session"], record["steps"]
    require(session["distinct"] and session["foreground"], "PTY ownership")
    require([s["forward"] for s in steps] == [True, False, True], "propagation")
    last = session["ns"]
    for step in steps:
        require(0 < last < step["sent"]["ns"] < step["received"]["ns"] < cleanup["ns"], "order")
        last = step["received"]["ns"]
    small, large = [64, 16], [80, 21]
    return [sample(steps[0], small, small), sample(steps[1], large, small), sample(steps[2], large, large)]


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes()))))
