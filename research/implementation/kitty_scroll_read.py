"""Compare typed acknowledgements, ordinary text and calibrated image motion offline."""
import base64
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
from colour.read import reply
from observe import children, require, stripe

REFERENCE = b"\x1b[H\x1b[48;2;0;240;32m          \x1b[0m"


def placement(screen):
    require("failure" not in screen, "missing stripe")
    w, h = stripe(screen, 80)
    x, y = screen["stripe"][:2]
    box, count = screen["box"], screen["pixels"]
    require(y + 24*h <= screen["dimensions"][1], "viewport")
    require(count >= 0 and (box is None) == (count == 0), "pixel data")
    if not count:
        return "absent"
    for name, offset in (("placed", 2), ("scrolled", 1)):
        target = [x + 4*w, y + offset*h, x + 8*w, y + (offset + 2)*h]
        if box == target and .95 <= count / (8*w*h) <= 1:
            return name
    return "other"


def inspect(sample, data, cursor, lines, colour, image_id=None):
    marker = b"\x1b7\x1b[15;1H\x1b[48;2;%d;%d;%dm \x1b[0m\x1b8" % colour
    raw = reply(sample, data + marker + b"\x1b[6n")
    require(450_000_000 <= sample["end_ns"] <= sample["observed_ns"], "response window")
    require(raw.count(cursor) == 1 and (raw.startswith(cursor) or raw.endswith(cursor)), "cursor")
    require(sample["lines"] == lines, "text movement or following output")
    message = raw.replace(cursor, b"")
    if not message:
        return None
    match = re.fullmatch(rb"\x1b_Gi=(\d+);(OK|E[A-Z0-9_]+:[ -~]+)\x1b\\", message)
    require(match and int(match[1]) == image_id, "unexpected image response")
    return match[2].decode()


def series(row, key):
    require(placement(row["blank"][key]) == "absent", "contaminated reference")
    results = {}
    for arm in ("normal", "quiet"):
        states = results[arm] = {}
        for phase in ("query", "placed", "scrolled", "deleted"):
            screen = row[arm][phase][key]
            states[phase] = placement(screen)
            r, g, b = screen["marker"]
            difference = r - max(g, b) if phase in ("query", "scrolled") else b - max(r, g)
            require(difference > 100, f"stale frame at {arm} {phase}")
        require(states["query"] == "absent", "uncleared surface")
    require(results["normal"]["placed"] == "placed", "positive placement")
    return results


def read(record):
    require((record["question"], record["method"]) == ("Q10.1", "M10.3d"), "wrong comparison")
    (_, row), = children(record, ("direct",))
    require(reply(row["warmup"], b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", "warmup")
    blank = row["blank"]
    require(bytes.fromhex(blank["sent"]) == REFERENCE and blank["lines"] == []
            and 0 < blank["observed_ns"]
            and all(0 < t < min(4_000_000_000, blank["observed_ns"]) for t in blank["missing_ns"]),
            "blank reference")

    for sample in (blank, *row["normal"].values(), *row["quiet"].values()):
        require(sample["size"] == [80, 24], "viewport")
        require(sample.get("end_ns", 0) < sample["kitty"]["elapsed_ns"] < sample["quartz"]["elapsed_ns"]
                <= sample["observed_ns"], "observation order")
    red, blue = (255, 0, 0), (0, 0, 255)
    label, moved = [[7, "[tile]"]], [[6, "[tile]"]]
    tile = base64.b64encode(b"\xff\x00\xf0" * 64)
    results = {}
    for name, quiet in (("normal", b""), ("quiet", b",q=2")):
        steps = row[name]
        query = inspect(steps["query"], b"\x1b[2J" + REFERENCE + b"\x1b[7;1H[tile]\x1b[3;5H"
                        b"\x1b_Gi=72,s=1,v=1,a=q,t=d,f=24" + quiet + b";AAAA\x1b\\",
                        b"\x1b[3;5R", label, red, 72)
        transfer = inspect(steps["placed"], b"\x1b_Ga=T,f=24,s=8,v=8,i=73,c=4,r=2,t=d" + quiet +
                           b";" + tile + b"\x1b\\\x1b[8;1H", b"\x1b[8;1R", label, blue, 73)
        inspect(steps["scrolled"], b"\x1b[S" + REFERENCE + b"\x1b[8;1H", b"\x1b[8;1R", moved, red)
        inspect(steps["deleted"], b"\x1b_Ga=d,d=I,i=73\x1b\\AFTER", b"\x1b[8;6R",
                moved + [[8, "AFTER"]], blue)
        results[name] = dict(query=query, transfer=transfer)

    surfaces = {}
    for key in ("kitty", "quartz"):
        try:
            surfaces[key] = series(row, key)
        except ValueError as error:
            surfaces[key] = dict(excluded=str(error))
    require(any("excluded" not in value for value in surfaces.values()), f"no calibrated surface {surfaces}")
    return dict(replies=results, surfaces=surfaces)


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
