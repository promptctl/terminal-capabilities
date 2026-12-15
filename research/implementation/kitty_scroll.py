"""M10.3. Direct Kitty tile and ordinary output across one explicit scroll."""
import base64
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface

REPLIES = rb"(?:\x1b_Gi=\d+;[^\x1b]{1,256}\x1b\\|\x1b\[\d+;\d+R)*"
TILE = base64.b64encode(bytes([255, 0, 240]) * 64)


def measure(root, data):
    from PIL import ImageChops

    start = time.monotonic_ns()
    sample = surface.ask(data + b"\x1b[6n", REPLIES, .45)
    image = surface.screenshot(root)
    x, y, w, h = stripe = surface.locate(image)
    r, g, b = image.split()
    mask = ImageChops.subtract(ImageChops.darker(r, b), g).point(lambda p: 255 if p > 100 else 0)
    text = surface.control(root, "get-text", "--extent", "screen")
    lines = [[i, line.rstrip()] for i, line in enumerate(text.splitlines(), 1) if line.strip()]
    sample.update(dimensions=image.size, stripe=stripe, reference=image.getpixel((x + w, y + h//2)),
                  size=list(os.get_terminal_size(1)), box=mask.getbbox(), pixels=mask.histogram()[255],
                  lines=lines, observed_ns=time.monotonic_ns() - start)
    return sample


def observe(root, route, row):
    with surface.owner(row):
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", REPLIES, 1)
        for name, quiet in (("normal", b""), ("quiet", b",q=2")):
            steps = row[name] = {}
            steps["query"] = measure(root, b"\x1b[2J" + surface.CALIBRATION + b"\x1b[7;1H[tile]\x1b[3;5H"
                                    b"\x1b_Gi=72,s=1,v=1,a=q,t=d,f=24" + quiet + b";AAAA\x1b\\")
            steps["placed"] = measure(root, b"\x1b_Ga=T,f=24,s=8,v=8,i=73,c=4,r=2,t=d" + quiet +
                                      b";" + TILE + b"\x1b\\\x1b[8;1H")
            steps["scrolled"] = measure(root, b"\x1b[S" + surface.CALIBRATION + b"\x1b[8;1H")
            steps["deleted"] = measure(root, b"\x1b_Ga=d,d=I,i=73\x1b\\AFTER")


if __name__ == "__main__":
    surface.run("Q10.1", "M10.3", observe, routes=("direct",))
