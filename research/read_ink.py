"""M23.2 and M24.1 offline checks of Ink, native flags and the PTY output path."""
import json
import re
import sys
from pathlib import Path

QUERY = b"\033[?u"
OPEN = b"\033[?2026h"
CLOSE = b"\033[?2026l"
READY = b"Pick x"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def replay(name, case):
    require(case["exit"] == 0 and case["restored"] is True, "Failed child or cleanup")
    disabled = name == "disabled"
    require(case["app"]["mode"] == ("disabled" if disabled else "auto"), "Wrong Ink option")
    controls = {}
    stream = bytearray()
    query_ns = None
    last = 0
    for ns, kind, data in case["events"]:
        require(ns >= last, "Invalid chronology")
        last = ns
        raw = bytes.fromhex(data)
        if kind == "output":
            stream.extend(raw)
            if query_ns is None and QUERY in stream:
                query_ns = ns
        else:
            require(kind not in controls, "Duplicate control")
            controls[kind] = (ns, raw, len(stream))
    order = ["entry", "active", "key", "after"]
    if not disabled:
        order[1:1] = ["response", "release"]
    require(list(controls) == order and controls["entry"][2] == 0
            and controls["key"][1] == b"x" and controls["after"][2] == len(stream), "Missing controls")
    flags = []
    for key in ("entry", "active", "after"):
        match = re.fullmatch(rb"\033\[\?(\d+)u", controls[key][1])
        require(match, "Unobserved flag state")
        flags.append(int(match[1]))
    require(flags[0] == 0, "Nonzero entry flags")
    active_ns, _, boundary = controls["active"]
    initial = stream[:boundary]
    require(OPEN in initial and READY in initial and CLOSE in initial
            and initial.index(OPEN) < initial.index(READY) < initial.index(CLOSE), "Unverified frame")
    require(stream.count(QUERY) == int(not disabled), "Unexpected Ink query count")
    details = "no query"
    if not disabled:
        ns, sent, position = controls["response"]
        release, delivered, released_at = controls["release"]
        require(QUERY in stream[:position] and sent == delivered == controls["entry"][1],
                "Missing request or changed answer")
        delay = release - ns
        elapsed = release - query_ns
        require((delay >= 320_000_000 if name == "held" else elapsed < 200_000_000)
                and active_ns - release >= 250_000_000, "Wrong delivery interval")
        offset = stream.index(QUERY)
        when = ("before" if offset < initial.index(OPEN) else
                "during" if offset < initial.index(CLOSE) else "after")
        details = (f"query {when} first frame, observed to release {elapsed/1e6:.3f} ms, "
                   f"held {delay/1e6:.3f} ms")
        frame = initial.index(OPEN)
        printable = b"^[" + delivered[1:]
        if name in ("echo", "quiet"):
            require(released_at <= frame, "Release after frame began")
        if released_at <= frame:
            details += f", printable copies before frame {initial[released_at:frame].count(printable)}"
    # [LAW:behavior-not-structure] Check the application's public event, independent of pushes and pops.
    keys = case["app"]["keys"]
    seen = "one plain x" if keys == [{"input": "x", "ctrl": False, "meta": False}] else repr(keys)
    push = stream.count(b"\033[>1u")
    pop = stream.count(b"\033[<u")
    err = bytes.fromhex(case["stderr_hex"])
    require(re.fullmatch(rb"(?:\x1b\[\?25h)*", err), "Unexpected stderr")
    shows = stream.count(b"\033[?25h")
    return (f"{name} · {details} · push/pop {push}/{pop} · flags {flags} · hook {seen} · PTY cursor shows {shows}"
            f" · piped stderr {err.hex() or 'empty'}")


def echo_control(cases):
    on, off = cases["echo"], cases["quiet"]
    mask = on["echo_mask"]
    require(mask > 0 and mask & (mask - 1) == 0 and off["echo_mask"] == mask, "Missing ECHO mask")
    before, quiet = on["lflags"], off["lflags"]
    require(len(before) == len(quiet) == 3 and before[0] ^ quiet[0] == mask and before[0] & mask,
            "Entry flags differ outside ECHO or wrong polarity")
    require(before == [before[0]] * 3 and quiet == [quiet[0]] * 3, "Flags changed during delivery")
    return f"Entry and both delivery samples · ECHO {mask:#x} · on {before[0]:#x} · off {quiet[0]:#x}"


def summary(record):
    study = record["question"], record["method"]
    echo = study == ("Q24.1", "M24.1")
    require((echo or study == ("Q23.1", "M23.2"))
            and "failure" not in record and record["host_exit"] == 0, "Invalid Ink record")
    child = record["child"]
    require("failure" not in child and child["restored"] is True
            and child["host"] == "WezTerm" and child["grid"] == [80, 24], "Host control")
    cases = child["cases"]
    require(list(cases) == (["echo", "quiet"] if echo else ["disabled", "prompt", "held"]), "Missing Ink case")
    return [f"Ink {record['versions']['ink']} · WezTerm {child['version']}",
            *([echo_control(cases)] if echo else []),
            *(replay(name, case) for name, case in cases.items())]


if __name__ == "__main__":
    print(*summary(json.loads(Path(sys.argv[1]).read_bytes())), sep="\n")
