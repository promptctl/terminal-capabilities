"""M22.2. Independent frame close with a calibrated open and closed surface."""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface
from colour import collect

MODE = b"\x1b[?2026$p"
RESPONSES = rb"(?:\x1b\[\?2026;[0-4]\$y)*"


def observe(root, route, row):
    with surface.owner(row):
        row["pixels_sha256"] = surface.digest(collect.__file__)
        row["initial"] = surface.ask(b"\x1b[3;7H\x1b[6n", rb"\x1b\[\d+;\d+R", 1)
        row["frames"] = []
        for interrupt in (False, True):
            frame = {"writes": [], "images": {}, "interrupted": False}
            row["frames"].append(frame)
            start = time.monotonic_ns()

            def send(raw):
                surface.emit(raw)
                frame["writes"].append([raw.hex(), time.monotonic_ns() - start])

            def observe_screen(name):
                begin = time.monotonic_ns() - start
                pixels = collect.pixels(root)
                frame["images"][name] = dict(start=begin, end=time.monotonic_ns() - start, pixels=pixels)

            send(surface.CALIBRATION + b"\r\n\x1b[2K" + MODE)
            frame["pre"] = surface.incoming(.2, RESPONSES).hex()
            observe_screen("baseline")
            try:
                send(b"\x1b[?2026hFRAME" + MODE)
                time.sleep(.04)
                observe_screen("open")
                frame["before"] = surface.incoming(.04, RESPONSES).hex()
                if interrupt:
                    raise InterruptedError("controlled")
            except InterruptedError as exc:
                if str(exc) != "controlled":
                    raise
                frame["interrupted"] = True
            finally:
                send(b"\x1b[?2026l")
            frame["after"] = surface.incoming(.22, RESPONSES).hex()
            observe_screen("closed")
            frame["cursor"] = surface.ask(b"\x1b[6n", rb"\x1b\[\d+;\d+R", .25)


if __name__ == "__main__":
    surface.run("Q22.1", "M22.2", observe)
