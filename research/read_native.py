"""Offline M22.1 replay. The two clocks describe different observers."""
import json
import re
import sys
from pathlib import Path

CSI = b"\x1b["
QUERIES = {"mode": b"\x1b[?2026$p", "cursor": b"\x1b[7;13H\x1b[6n", "keyboard": b"\x1b[?u\x1b[c"}
FRAME = re.compile(rb"\x1b\[(?:\?[0-9;]*[cu]|\?2026;[0-4]\$y|[0-9]+;[0-9]+R)")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def frames(chunks, start, end):
    """Frame a continuous stream and attribute completion to its last byte."""
    stream = bytearray()
    times = []
    last = start
    for ns, data in chunks:
        require(last <= ns <= end and data, "Invalid read order")
        raw = bytes.fromhex(data)
        require(raw.hex() == data, "Noncanonical bytes")
        stream.extend(raw)
        times.extend([ns] * len(raw))
        last = ns
    frames = list(FRAME.finditer(stream))
    require(b"".join(m[0] for m in frames) == stream, "Unclassified or partial input")
    return [(m[0], times[m.start()], times[m.end()-1]) for m in frames]


def exchange(row, name, phase):
    op = CSI + (b"?2026h" if phase == "update" else b"?2026l")
    require(row["request"] == (op + QUERIES[name]).hex(), "Wrong probe")
    written, close, closed, end = (row[k + "_ns"] for k in ("written", "close", "closed", "end"))
    require(0 <= written <= close <= closed <= end and close - written >= 300_000_000
            and end - closed >= 250_000_000, "Short or reversed window")
    require(all(ns < close for ns, _ in row["early"]) and
            all(ns >= closed for ns, _ in row["late"]), "Read on wrong side of close")
    result = []
    for raw, start, finish in frames(row["early"] + row["late"], written, end):
        when = "before" if finish < close else "after" if start >= closed else "split"
        result.append(f"{raw[2:].decode()} {when} close at {finish/1e6:.3f} ms")
    return ", ".join(result) if result else "silent through both windows"


def caller(row, phase):
    require(row["exit"] == 0 and row["settings_unchanged"] is True, "Caller failed or changed settings")
    begin, call, returned, frame, close = (row[k + "_ns"] for k in ("open", "call", "return", "frame", "close"))
    order = (call, returned, begin) if phase == "before" else (begin, call, returned)
    require(0 <= order[0] <= order[1] <= order[2] <= frame <= close, "Wrong frame schedule")
    require(row["observed_ns"] >= 300_000_000, "Short successor window")
    result = row["result"]
    require(result in ("supported", "unsupported") or result.startswith("error "), "Unknown API result")
    inputs = frames(row["remaining"], 0, row["observed_ns"])
    later = ", ".join(raw[2:].decode() for raw, _, _ in inputs) or "silent"
    return (f"{phase} · {result} · blocked {(returned-call)/1e6:.3f} ms · "
            f"frame written {frame/1e6:.3f} ms · closed {close/1e6:.3f} ms · successor {later}")


def summary(record):
    require("failure" not in record and record["runs"] and record["question"] == "Q22.1"
            and record["method"] == "M22.1", "Incomplete M22.1 run")
    lines = []
    for run in record["runs"]:
        child = run["child"]
        require(run["host_exit"] == 0 and "failure" not in child and child["restored"] is True
                and child["foreground"] is True, "Unverified host, PTY or cleanup")
        require(child["host"] == "WezTerm" and run["build"] == "wezterm " + child["version"],
                "Wrong host or build")
        require(child["grid"][0] >= 13 and child["grid"][1] >= 7, "Cursor outside grid")
        lines.append(f"{run['build']} · {child['term']} · {child['grid']}")
        for name in QUERIES:
            for phase in ("reset", "update"):
                outcome = exchange(child["probes"][name][phase], name, phase)
                lines.append(f"{name} {phase} · {outcome}")
        for phase in ("before", "inside"):
            lines.append(caller(child["calls"][phase], phase))
    return lines


if __name__ == "__main__":
    print(*summary(json.loads(Path(sys.argv[1]).read_bytes())), sep="\n")
