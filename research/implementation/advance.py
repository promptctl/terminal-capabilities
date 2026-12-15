"""M09.1. Cursor reports on either edge, then after a one-cell sentinel."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface

SAMPLES = ["x", "e\u0301", "·", "中", "❤\ufe0e", "❤\ufe0f", "🇺🇸", "👩‍💻"]
CPR = rb"(?:\x1b\[\d+;\d+R)*"


def observe(root, route, row):
    with surface.owner(row):
        row["start"] = surface.ask(b"\x1b[3;7H\x1b[6n", CPR, 1)
        row["mode"] = surface.ask(b"\x1b[?2027$p", rb"(?:\x1b\[\?2027;[0-4]\$y)?", .35)
        row["samples"] = []
        for edge in (1, 80):
            for text in SAMPLES:
                surface.emit(b"\x1b[2J")
                move = f"\x1b[5;{edge}H{text}\x1b[6n".encode()
                row["samples"].append(dict(sample=surface.ask(move, CPR, .15),
                                           sentinel=surface.ask(b"Y\x1b[6n", CPR, .15)))
        row["end"] = surface.ask(b"\x1b[3;7H\x1b[6n", CPR, .35)


if __name__ == "__main__":
    surface.run("Q09.1", "M09.1", observe)
