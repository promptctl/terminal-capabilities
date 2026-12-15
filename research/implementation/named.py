"""Pair named enquiries with an independently sampled coloured underline."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface
from colour import collect as colour


def observe(root, route, row):
    with surface.owner(row):
        row["pixels_sha256"] = surface.digest(colour.__file__)
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", rb"\x1b\[\d+;\d+R", 1)
        row["named"] = []
        for name in (b"TN", b"Smulx", b"NoSuchC2"):
            request = b"\x1bP+q" + name.hex().encode() + b"\x1b\\"
            row["named"].append(surface.ask(request, rb"(?:\x1bP[01]\+r[0-9a-fA-F=;]*\x1b\\)*", .35))
        frame = surface.CALIBRATION + b"\r\n     \x1b[4:3;58:2::255:0:0m     \x1b[0m     AFTER"
        row["frame"] = frame.hex()
        surface.emit(frame)
        row["control"] = surface.ask(b"\x1b[6n", rb"\x1b\[\d+;\d+R", .35)
        row["screen"] = colour.pixels(root)


if __name__ == "__main__":
    surface.run("Q05.2", "M05.2", observe)
