"""M18.2. Exercise one private palette entry and inspect every transition."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
import surface

REPORT = rb"(?:\x1b\]4;67;rgb:[\da-fA-F/]+(?:\x07|\x1b\\))?"
QUERY = b"\x1b]4;67;?\x1b\\"


def observe(root, route, row):
    with surface.owner(row):
        row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", rb"\x1b\[3;7R", 1)
        steps = row["steps"] = {}

        def inspect(name, raw=b""):
            sample = steps[name] = surface.ask(raw + QUERY, REPORT, .3)
            return bytes.fromhex(sample["reply"])

        initial = inspect("initial")
        if initial:
            original = initial.split(b";", 2)[-1].removesuffix(b"\x1b\\").removesuffix(b"\x07")
            try:
                custom = inspect("custom", b"\x1b]4;67;#123456\x1b\\")
                if custom and custom != initial:
                    try:
                        inspect("changed", b"\x1b]30001\x1b\\\x1b]4;67;#abcdef\x1b\\")
                        raise InterruptedError("controlled preview interruption")
                    except InterruptedError as error:
                        row["interruption"] = str(error)
                    finally:
                        inspect("popped", b"\x1b]30101\x1b\\")
                    inspect("reset", b"\x1b]104;67\x1b\\")
            finally:
                inspect("restored", b"\x1b]4;67;" + original + b"\x1b\\")
        row["end"] = surface.ask(b"\x1b[6n", rb"\x1b\[3;7R", .3)


if __name__ == "__main__":
    surface.run("Q18.2", "M18.2", observe)
