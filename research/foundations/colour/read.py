"""Compare selector-specific replies with independently measured patches."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from observe import children, require, stripe


def reply(sample, request):
    require(bytes.fromhex(sample["sent"]) == request and sample["end_ns"] > 0, "request")
    return bytes.fromhex(sample["reply"])


def colour(step, number):
    selector = b"\x1b]" + str(number).encode() + b";"
    data = reply(step[str(number)], selector + b"?\x1b\\")
    if not data:
        return None
    m = re.fullmatch(re.escape(selector) + rb"rgb:([\da-fA-F]{4})/([\da-fA-F]{4})/([\da-fA-F]{4})(?:\x07|\x1b\\)", data)
    require(m, "unmatched or ambiguous colour")
    return [int(c, 16) for c in m.groups()]


def compare(run):
    results = {}
    for route, row in children(run):
        require(reply(row["warmup"], b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", "startup")
        steps = row["steps"]
        require([s["inverse"] for s in steps] == [False, True, False], "missing reversal")
        samples = results[route] = []
        for step in steps:
            require(reply(step["control"], b"\x1b[6n") == b"\x1b[2;31R", "following cursor")
            state = b"7" if step["inverse"] else b"27"
            expected = (b"\x1b[H\x1b[48;2;0;240;32m          \x1b[0m\r\n\x1b[" + state +
                        b"m     \x1b[0m     \x1b[7m     \x1b[0m\x1b[4;58:2::255:0:0m     \x1b[0m     AFTER")
            require(bytes.fromhex(step["frame"]) == expected, "workload")
            screen = step["screen"]
            w, h = stripe(screen, 80)
            area = 5*w*h
            target, plain, reverse, line, reset, text = screen["patches"]
            for p in screen["patches"]:
                require(0 < p["count"] <= area and 0 <= p["red"] <= area, "patch area")
            require(reset == plain and plain["red"] == 0 and plain["count"] == area
                    and reverse["dominant"] != plain["dominant"] and reverse["count"] == area
                    and text["count"] < area and text["dominant"] == plain["dominant"], "patch controls")
            samples.append(dict(fg=colour(step, 10), bg=colour(step, 11), target=target["dominant"],
                                plain=plain["dominant"], reverse=reverse["dominant"], red=line["red"]))
    return results


if __name__ == "__main__":
    print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_bytes()))))
