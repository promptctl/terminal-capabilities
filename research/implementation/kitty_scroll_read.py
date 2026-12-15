"""Compare typed acknowledgements, lexical text and calibrated image motion offline."""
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
    w, h = stripe(screen, 80)
    x, y = screen["stripe"][:2]
    box, count = screen["box"], screen["pixels"]
    require(screen["size"] == [80, 24] and y + 24*h <= screen["dimensions"][1], "viewport")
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
    r, g, b = sample["marker"]
    require((r - max(g, b) if colour[0] else b - max(r, g)) > 100, "stale frame")
    message = raw.replace(cursor, b"")
    if not message:
        return None
    match = re.fullmatch(rb"\x1b_Gi=(\d+);(OK|E[A-Z0-9_]+:[ -~]+)\x1b\\", message)
    require(match and int(match[1]) == image_id, "unexpected image response")
    return match[2].decode()


def read(record):
    require((record["question"], record["method"]) == ("Q10.1", "M10.3c"), "wrong comparison")
    (_, row), = children(record, ("direct",))
    require(reply(row["warmup"], b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", "warmup")
    blank = row["blank"]
    require(bytes.fromhex(blank["sent"]) == REFERENCE and blank["lines"] == []
            and placement(blank) == "absent" and 0 < blank["observed_ns"]
            and all(0 < t < min(4_000_000_000, blank["observed_ns"]) for t in blank["missing_ns"]),
            "blank reference")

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
        states = {stage: placement(steps[stage]) for stage in ("query", "placed", "scrolled", "deleted")}
        require(states["query"] == "absent", "uncleared surface")
        results[name] = dict(query=query, transfer=transfer, states=states)
    require(results["normal"]["states"]["placed"] == "placed", "positive placement")
    return results


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
