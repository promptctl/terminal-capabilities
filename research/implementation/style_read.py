"""Replay M03.1 from the intercepted callbacks, cell attributes and lossless Chrome crops."""
from base64 import b64decode
import json
from pathlib import Path
import sys
import zlib

LABEL = "PSSDDCC[there]END"
DIRECT = "https://example.org"
TARGET = DIRECT + "/ref?q=b6#section"
# [LAW:verifiable-goals] Check the wire stimulus independently of either renderer.
FRAMES = {
    "DIRECT": "PSSDDCC[\x1b]8;;" + DIRECT + "\x07there\x1b]8;;\x07]END",
    "PLAIN": LABEL,
    "EFFECT": ("P\x1b[4mSS\x1b[24m\x1b[4:2mDD\x1b[24m\x1b[4:3mCC\x1b[24m"
               "[\x1b]8;;" + TARGET + "\x1b\\there\x1b]8;;\x1b\\]END"),
}


def crop(row, marker, geometry):
    frame = "\x1b[?25l\x1b[H\x1b[2J" + FRAMES.get(marker, "") + "\x1b[2;1H" + marker
    if row["marker"] != marker or bytes.fromhex(row["frame"]) != frame.encode():
        raise ValueError("wrong marker or frame")
    if row["grid"] != [80, 24] or geometry != tuple(row[k] for k in ("x", "y", "dx", "dy")):
        raise ValueError("wrong grid or geometry")
    text = LABEL if marker in FRAMES else ""
    cells, clicks = row["cells"], row["clicks"]
    if row["text"] != text or len(cells) != len(text) or len(clicks) != len(LABEL) - LABEL.index("["):
        raise ValueError("incomplete label, cells or clicks")
    if any(not isinstance(hits, list) or not all(isinstance(uri, str) for uri in hits) for hits in clicks):
        raise ValueError("malformed activation")
    if clicks[0] or any(clicks[6:]):
        raise ValueError("activated plain neighbour")
    if marker == "DIRECT" and clicks[1:6] != [[DIRECT]] * 5:
        raise ValueError("missing direct activation")
    if marker not in ("DIRECT", "EFFECT") and any(clicks):
        raise ValueError("activated plain or cleared control")
    if marker == "PLAIN" and cells != [[0, False, None]] * len(LABEL):
        raise ValueError("styled plain control")
    picture = row["pixels"]
    x, y, dx, dy = geometry
    if (picture["width"], picture["height"]) != (round(dx * len(LABEL)), round(dy)):
        raise ValueError("wrong screenshot size")
    rgba = zlib.decompress(b64decode(picture["rgba_zlib"], validate=True))
    if len(rgba) != 4 * picture["width"] * picture["height"]:
        raise ValueError("incomplete screenshot")
    blank = b"\0\0\0\xff" * (len(rgba) // 4)
    if (rgba == blank) != (not text):
        raise ValueError("stale cleared pixels or blank text")
    return rgba


def read(record):
    if (record["questions"], record["method"]) != (["Q02.1", "Q03.1"], "M03.1"):
        raise ValueError("wrong registration")
    if record["errors"] or record["pages"] != ["about:blank"] or not record["disconnected"]:
        raise ValueError("page errors, navigation or failed cleanup")
    rows = record["rows"]
    geometry = tuple(rows[0][k] for k in ("x", "y", "dx", "dy"))
    markers = ["DIRECT", "WIPE1", "PLAIN", "WIPE2", "EFFECT", "WIPE3"]
    patches = {m: crop(r, m, geometry) for r, m in zip(rows, markers, strict=True)}
    x, y, dx, dy = geometry
    if any(r.get("via") != [x + dx / 2, y + dy * 2.5] for r in rows):
        raise ValueError("missing cross-row control")
    effect = rows[4]
    width, height = effect["pixels"]["width"], effect["pixels"]["height"]

    # [LAW:behavior-not-structure] Compare only cell interiors to exclude edge antialiasing.
    def changes(start, end):
        counts = {}
        for line in range(height):
            offsets = (4 * (line * width + i) for i in range(round(start * dx) + 1, round(end * dx) - 1))
            count = sum(patches["PLAIN"][i:i+4] != patches["EFFECT"][i:i+4] for i in offsets)
            if count:
                counts[line] = count
        return counts

    return {"cells": effect["cells"], "activations": effect["clicks"][1:6],
            "exact_hits": sum(hits == [TARGET] for hits in effect["clicks"][1:6]),
            "changed_pixels_by_scanline": {LABEL[a:b]: changes(a, b)
                                           for a, b in [(0, 1), (1, 3), (3, 5), (5, 7), (7, 8), (13, 17)]}}


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes()))))
