"""Query a colour, then measure the screen with and without cell-local reverse video."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import surface


def pixels(root):
    screen = surface.screenshot(root)
    x, y, w, h = surface.locate(screen)
    row = {"dimensions": screen.size, "stripe": [x, y, w, h], "patches": []}
    row["reference"] = screen.getpixel((x + w, y + h//2))
    for start in (0, 5, 10, 15, 20, 25):
        patch = screen.crop((x+w*start, y+h, x+w*(start+5), y+2*h))
        pairs = sorted(patch.getcolors(5*w*h), reverse=True)
        row["patches"].append({"dominant": pairs[0][1], "count": pairs[0][0],
                               "red": sum(n for n, (r, g, b) in pairs if r-g > 120 and r-b > 120)})
    return row


def collect(root, route, row):
    with surface.owner(row):
        grammar = rb"(?:\x1b\]1[01];rgb:[\da-fA-F/]+(?:\x1b\\|\x07)|\x1b\[\d+;\d+R)*"
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", grammar, 1)
        row["steps"] = []
        for inverse in (False, True, False):
            step = dict(inverse=inverse)
            row["steps"].append(step)
            for number in (10, 11):
                step[str(number)] = surface.ask(b"\x1b]" + str(number).encode() + b";?\x1b\\", grammar, .35)
            patch = (surface.CALIBRATION + b"\r\n" + (b"\x1b[7m" if inverse else b"\x1b[27m")
                     + b"     \x1b[0m     \x1b[7m     \x1b[0m"
                     + b"\x1b[4;58:2::255:0:0m     \x1b[0m     AFTER")
            step["frame"] = patch.hex()
            surface.emit(patch)
            step["control"] = surface.ask(b"\x1b[6n", grammar, .35)
            step["screen"] = pixels(root)


if __name__ == "__main__":
    surface.run("Q18.1", "M18.1c", collect)
