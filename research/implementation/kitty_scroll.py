"""M10.3d. Direct Kitty tile and ordinary output across one explicit scroll."""
import base64
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface

REPLIES = rb"(?:\x1b_Gi=\d+;[^\x1b]{1,256}\x1b\\|\x1b\[\d+;\d+R)*"
TILE = base64.b64encode(bytes([255, 0, 240]) * 64)


def raster(image, start):
    from PIL import ImageChops

    sample = dict(dimensions=image.size, elapsed_ns=time.monotonic_ns() - start)
    try:
        x, y, w, h = sample["stripe"] = surface.locate(image)
    except ValueError as error:
        return dict(sample, failure=str(error))
    r, g, b = image.split()
    mask = ImageChops.subtract(ImageChops.darker(r, b), g).point(lambda p: 255 if p > 100 else 0)
    return dict(sample, reference=image.getpixel((x + w, y + h//2)),
                box=mask.getbbox(), pixels=mask.histogram()[255],
                marker=image.getpixel((x + w//2, y + 14*h + h//2)))


def picture(root, sample, start):
    from PIL import Image

    path = root / "renderer.png"
    surface.control(root, "screenshot", str(path))
    with Image.open(path) as png:
        sample["kitty"] = raster(png.convert("RGB"), start)
    path.unlink()
    sample["quartz"] = raster(surface.screenshot(root), start)
    text = surface.control(root, "get-text", "--extent", "screen")
    sample["size"] = list(os.get_terminal_size(1))
    sample["lines"] = [[i, line.rstrip()] for i, line in enumerate(text.splitlines(), 1) if line.strip()]
    sample["observed_ns"] = time.monotonic_ns() - start


def measure(root, steps, phase, data):
    start = time.monotonic_ns()
    colour = b"255;0;0" if phase in ("query", "scrolled") else b"0;0;255"
    marker = b"\x1b7\x1b[15;1H\x1b[48;2;" + colour + b"m \x1b[0m\x1b8"
    sample = steps[phase] = surface.ask(data + marker + b"\x1b[6n", REPLIES, .45)
    picture(root, sample, start)


def ready(root, row):
    start = time.monotonic_ns()
    blank = row["blank"] = dict(sent=surface.CALIBRATION.hex(), missing_ns=[])
    surface.emit(surface.CALIBRATION)
    while True:
        picture(root, blank, start)
        failed = [blank[k]["failure"] for k in ("kitty", "quartz") if "failure" in blank[k]]
        if not failed or blank["observed_ns"] >= 4_000_000_000:
            return
        if any(not message.startswith("no reference stripe") for message in failed):
            return
        blank["missing_ns"].append(blank["observed_ns"])
        time.sleep(.04)


def observe(root, route, row):
    with surface.owner(row):
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", REPLIES, 1)
        ready(root, row)
        for name, quiet in (("normal", b""), ("quiet", b",q=2")):
            steps = row[name] = {}
            measure(root, steps, "query", b"\x1b[2J" + surface.CALIBRATION + b"\x1b[7;1H[tile]\x1b[3;5H"
                    b"\x1b_Gi=72,s=1,v=1,a=q,t=d,f=24" + quiet + b";AAAA\x1b\\")
            measure(root, steps, "placed", b"\x1b_Ga=T,f=24,s=8,v=8,i=73,c=4,r=2,t=d" + quiet +
                    b";" + TILE + b"\x1b\\\x1b[8;1H")
            measure(root, steps, "scrolled", b"\x1b[S" + surface.CALIBRATION + b"\x1b[8;1H")
            measure(root, steps, "deleted", b"\x1b_Ga=d,d=I,i=73\x1b\\AFTER")


if __name__ == "__main__":
    surface.run("Q10.1", "M10.3d", observe, routes=("direct",))
