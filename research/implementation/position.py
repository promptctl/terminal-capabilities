"""Measure which coordinate a private terminal reports at wrap and margins."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface


def observe(root, route, row):
    grammar = rb"(?:\x1b\[\d+;\d+R)*"
    with surface.owner(row):
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", grammar, 1)
        row["steps"] = []
        try:
            for move in (b"\x1b[4;8r\x1b[5;7H", b"\x1b[?6h\x1b[2;7H",
                         b"\x1b[?6l\x1b[5;80HX", b"Y", b"\x1b[8;80HX", b"Y"):
                row["steps"].append(surface.ask(move + b"\x1b[6n", grammar, .25))
        finally:
            row["reset"] = surface.ask(b"\x1b[?6l\x1b[r\x1b[3;7H\x1b[6n", grammar, .25)


if __name__ == "__main__":
    surface.run("Q16.2", "M16.3", observe)
