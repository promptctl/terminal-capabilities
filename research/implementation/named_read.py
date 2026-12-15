"""Compare a named advertisement with the measured mark, without a detector."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "foundations"))
from observe import children, require, stripe
from colour.read import reply


def advertised(probe, name):
    echoed = name.encode().hex()
    data = reply(probe, b"\x1bP+q" + echoed.encode() + b"\x1b\\")
    if not data:
        return "silent"
    report = re.fullmatch(rb"\x1bP([01])\+r((?:[\da-fA-F]{2})*)(?:=((?:[\da-fA-F]{2})*))?\x1b\\", data)
    require(report, "ambiguous named response")
    status, key, value = report.groups()
    if not key:
        return "unnamed"
    require(key.decode().lower() == echoed, "echo mismatch")
    if status == b"0":
        require(value is None, "refusal with value")
        return "refused"
    return "present" if value is None else "hex:" + value.decode().lower()


def read(record):
    result = {}
    for route, row in children(record):
        require(reply(row["warmup"], b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", "startup")
        require(reply(row["control"], b"\x1b[6n") == b"\x1b[2;21R", "adjacent control")
        expected = (b"\x1b[H\x1b[48;2;0;240;32m          \x1b[0m\r\n     "
                    b"\x1b[4:3;58:2::255:0:0m     \x1b[0m     AFTER")
        require(bytes.fromhex(row["frame"]) == expected, "workload")
        w, h = stripe(row["screen"], 80)
        blank, mark, reset, text, *rest = row["screen"]["patches"]
        require(blank == reset and blank["count"] == w*h*5 and blank["red"] == 0
                and text["dominant"] == blank["dominant"] and text["count"] < blank["count"]
                and 0 <= mark["red"] <= w*h*5 and mark["dominant"] == blank["dominant"], "patch control")
        names = ("TN", "Smulx", "NoSuchC2")
        require(len(row["named"]) == len(names), "missing enquiry")
        result[route] = dict(red=mark["red"], **{key: advertised(sample, key)
                                                for key, sample in zip(names, row["named"])})
    return result


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
