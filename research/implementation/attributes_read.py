"""Replay M03.2 from the bytes and cell records alone."""
import hashlib
import json
from pathlib import Path
import sys

DISPLAY = Path(__file__).resolve().parents[1] / "display"
TEXT = "PAXRT.:BbFfIiVvSsOoUuCcDdHhKLlEND"
FLAGS = dict(zip("BFIVSO", ("bold", "faint", "italic", "inverse", "strike", "overline")))
LINES = {"U": ("single", 1), "C": ("curly", 3), "D": ("dotted", 4), "H": ("dashed", 5)}
# Raw @xterm/headless 6.0.0 colour modes, with foreground and background before inversion.
BASIC, INDEXED, RGB = 0x1000000, 0x2000000, 0x3000000
YELLOW, BLUE = [BASIC, 3], [BASIC, 4]
DEFAULT = [0, -1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stimulus(route):
    swatches = (b"\x1b[38;2;94;135;175mR\x1b[38;2;96;135;175mT" if route == "direct"
                else b"\x1b[38;5;67mR\x1b[38;5;67mT")
    return (b"P\x1b[31;44mA\x1b[38;5;196;48;5;17mX" + swatches + b"\x1b[0m.\x1b[33;44m:"
            b"\x1b[1mB\x1b[22mb\x1b[2mF\x1b[22mf\x1b[3mI\x1b[23mi\x1b[7mV\x1b[27mv"
            b"\x1b[9mS\x1b[29ms\x1b[53mO\x1b[55mo\x1b[4mU\x1b[24mu\x1b[4:3mC\x1b[24mc"
            b"\x1b[4:4mD\x1b[24md\x1b[4:5mH\x1b[24mh\x1b[4:3;58:2::255:0:0mK\x1b[59mL"
            b"\x1b[24ml\x1b[0mEND").hex()


def plain(cell, fg=DEFAULT, bg=DEFAULT):
    return (cell["fg"] == cell["line"] == fg and cell["bg"] == bg
            and cell["flags"] == [] and cell["underline"] == 0)


def controls(route, row):
    require("failure" not in row and row["disposed"] is True and row["write_ns"] > 0, "parser setup or cleanup")
    require(row["input_hex"] == stimulus("direct") and row["delivered_hex"] == stimulus(route), "stimulus")
    cells = row["cells"]
    require(row["grid"] == [80, 24] and row["cursor"] == [len(TEXT), 0] and row["text"] == TEXT
            and [cell["text"] for cell in cells] == list(TEXT), "incomplete row")
    for cell in cells:
        require(type(cell["underline"]) is int and 0 <= cell["underline"] <= 5
                and isinstance(cell["flags"], list) and set(cell["flags"]) <= set(FLAGS.values()), "attributes")
        for key in ("fg", "bg", "line"):
            mode, value = cell[key]
            limit = {0: 0xffffff if key == "line" else -1, BASIC: 15, INDEXED: 255, RGB: 0xffffff}
            require(mode in limit and type(value) is int and (-1 if mode == 0 else 0) <= value <= limit[mode],
                    "colour")
    # [LAW:single-enforcer] END repeats the D marker. Check the suffix separately.
    marked = {cell["text"]: cell for cell in cells[:-3]}
    require(all(plain(cell) for cell in [marked["P"], marked["."], *cells[-3:]]), "plain control or final reset")
    require(plain(marked["A"], [BASIC, 1], BLUE) and plain(marked["X"], [INDEXED, 196], [INDEXED, 17])
            and plain(marked[":"], YELLOW, BLUE), "colour control")
    return marked


def compare(cells):
    def styled(mark, flags, underline):
        cell = cells[mark]
        return (cell["fg"] == YELLOW and cell["bg"] == BLUE and cell["flags"] == flags
                and cell["underline"] == underline)

    def inherited(mark):
        # A default line mode can report the current foreground value.
        return cells[mark]["line"] in ([0, YELLOW[1]], YELLOW)

    # [LAW:verifiable-goals] An unexpected next cell is a reset outcome, not a failed fixture.
    changed = [name for mark, name in FLAGS.items() if not (styled(mark, [name], 0) and inherited(mark))]
    changed += [name for mark, (name, style) in LINES.items() if not (styled(mark, [], style) and inherited(mark))]
    leaks = [mark.lower() for mark in [*FLAGS, *LINES, "L"] if not plain(cells[mark.lower()], YELLOW, BLUE)]
    red = styled("K", [], 3) and cells["K"]["line"] == [RGB, 0xff0000]
    curly = styled("L", [], 3)
    swatches = [cells[m]["fg"] for m in "RT"]
    controlled = all(plain(cells[m], cells[m]["fg"], [INDEXED, 17]) for m in "RT")
    return dict(swatches=swatches, swatch_controls=controlled,
                same_index=(swatches[0] == swatches[1] and swatches[0][0] == INDEXED) if controlled else None,
                changed=changed, leaks=leaks, red_curly=red, after_59=cells["L"]["line"],
                still_curly=curly, line_inherits_foreground=inherited("L") if red and curly else None)


def read(record):
    require(record["method"] == "M03.2" and record["questions"] == ["Q03.1", "Q18.1"]
            and record["engine"] == "@xterm/headless" and record["version"] == "6.0.0"
            and record["engine_sha256"] == "17a90b650cf6b77cce2b98c4063884d43545e4ce177a54b76ccfc906f1aacaed",
            "method or engine")
    for field, file in (("recorder_sha256", "attributes.mjs"), ("lock_sha256", "package-lock.json")):
        require(record[field] == hashlib.sha256((DISPLAY / file).read_bytes()).hexdigest(), file)
    require(set(record["runs"]) == {"direct", "translated"}, "missing route")
    return {route: compare(controls(route, row)) for route, row in record["runs"].items()}


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes()))))
