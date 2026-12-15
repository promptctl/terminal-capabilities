"""Distinguish a returned custom entry from a reset to the initial default."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
from observe import children, require
from colour.read import reply


def read(record):
    results = {}
    for route, row in children(record):
        require(reply(row["warmup"], b"\x1b[3;7H\x1b[6n") == reply(row["end"], b"\x1b[6n")
                == b"\x1b[3;7R", "cursor")
        steps = row["steps"]

        def value(key, change=b""):
            raw = reply(steps[key], change + b"\x1b]4;67;?\x1b\\")
            if not raw:
                return None
            match = re.fullmatch(rb"\x1b\]4;67;(rgb:[\da-fA-F]{4}/[\da-fA-F]{4}/[\da-fA-F]{4})(?:\x07|\x1b\\)", raw)
            require(match, "unexpected palette response")
            return match[1].decode()

        initial = value("initial")
        if initial is None:
            require(list(steps) == ["initial"], "changed without original")
            results[route] = {"skipped": "no original"}
            continue
        custom = value("custom", b"\x1b]4;67;#123456\x1b\\")
        require(custom == "rgb:1212/3434/5656" and custom != initial, "custom baseline")
        changed = value("changed", b"\x1b]30001\x1b\\\x1b]4;67;#abcdef\x1b\\")
        require(changed == "rgb:abab/cdcd/efef" and row["interruption"] == "controlled preview interruption",
                "no interruption with preview active")
        popped = value("popped", b"\x1b]30101\x1b\\")
        reset = value("reset", b"\x1b]104;67\x1b\\")
        require(value("restored", b"\x1b]4;67;" + initial.encode() + b"\x1b\\") == initial, "final restoration")
        results[route] = dict(initial=initial, custom=custom, changed=changed, popped=popped, reset=reset)
    return results


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
