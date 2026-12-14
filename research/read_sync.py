"""Replay the parser's ordered data log without invoking xterm.js."""
import re

MODE = "\x1b[?2026$p"
RESET = "\x1b[?2026l"
CPR = "\x1b[7;13R"


def inspect(events, update):
    """Keep the point when a frame becomes complete, including across chunks."""
    # [LAW:parse-dont-validate] The write schedule is a control, the emission order is evidence.
    change = "\x1b[?2026h" if update else RESET
    writes = ["\x1b[7;13H", MODE, change, MODE, "\x1b[6n", RESET, MODE]
    expected = [(kind, data) for w in writes for kind, data in (("write", w), ("complete", None))]
    expected.append(("disposed", None))
    controls = [(e["kind"], e.get("data")) for e in events if e["kind"] != "data"]
    if controls != expected or events[-1]["kind"] != "disposed":
        raise ValueError("Incomplete parser control sequence")
    stream = ""
    positions = []
    last = 0
    for index, event in enumerate(events):
        if type(event["ns"]) is not int or event["ns"] < last:
            raise ValueError("Unordered emission log")
        last = event["ns"]
        if event["kind"] == "data":
            stream += event["data"]
            positions.extend([index] * len(event["data"]))
    frames = list(re.finditer(r"\x1b\[\?2026;([0-4])\$y|\x1b\[\d+;\d+R", stream))
    if "".join(m[0] for m in frames) != stream:
        raise ValueError("Incomplete or unrelated parser data")
    reports = [m for m in frames if m[1]]
    states = [m[1] for m in reports]
    if states != ["2", "1" if update else "2", "2"]:
        raise ValueError(f"Mode control failed {states}")
    write_indices = [i for i, e in enumerate(events) if e["kind"] == "write"]
    for match, index in zip(reports, (1, 3, 6), strict=True):
        end = write_indices[index+1] if index < 6 else len(events)
        if not write_indices[index] < positions[match.start()] <= positions[match.end()-1] < end:
            raise ValueError("Mode not confirmed during its control step")
    probes = [m for m in frames if not m[1]]
    if any(positions[m.start()] < write_indices[4] for m in probes):
        raise ValueError("CPR preceded probe")
    if not probes:
        return "unanswered through disposal"
    if len(probes) != 1 or probes[0][0] != CPR:
        return "different cursor response"
    first, end = positions[probes[0].start()], positions[probes[0].end()-1]
    if end < write_indices[5]:
        return "complete before close"
    return "split across close" if first < write_indices[5] else "emitted after close"


def summary(record):
    if ("failure" in record or (record["question"], record["method"]) != ("Q06.1", "M06.1")
            or record["grid"] != [80, 24] or record["engine"] != "6.0.0"):
        raise ValueError("Wrong sync fixture")
    plain = inspect(record["baseline"], False)
    if plain != "complete before close":
        raise ValueError(f"Baseline CPR control failed, {plain}")
    return [f"Headless 6.0.0 · reset {plain} · synchronised {inspect(record['update'], True)}"]


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    print(*summary(json.loads(Path(sys.argv[1]).read_text())), sep="\n")
