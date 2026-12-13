"""Replay detached background records offline. A changed observation is a result, not a parse error."""
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observation(case, style):
    # [LAW:parse-dont-validate] Only the controlled pair can answer this question.
    require(type(case["attached"]) is int and case["attached"] == 0, "client attached")
    require(case["restored"] is True, "input mode was not restored")
    require(case["window_style"] == case["window_active_style"] == style, "wrong pane styles")
    require(case["request_hex"] == "1b5d31313b3f07", "wrong request")
    elapsed = case["elapsed_ms"]
    require(math.isfinite(elapsed) and elapsed >= 150, "incomplete observation window")
    require(re.fullmatch(r"(?:[0-9a-f]{2}){0,4096}", case["reply_hex"]), "invalid reply hex")
    raw = bytes.fromhex(case["reply_hex"])
    if not raw:
        return "silent"
    match = re.fullmatch(rb"\x1b\]11;rgb:([0-9a-fA-F]{4}/[0-9a-fA-F]{4}/[0-9a-fA-F]{4})(?:\x07|\x1b\\)", raw)
    if not match:
        return "unclassified bytes"
    return match[1].decode("ascii").lower()


def replay(record):
    revision = record["question"], record["method"]
    require(revision in (("Q01.1", "M01.1"), ("Q01.2", "M01.2")), "unknown revision")
    extended = revision[0] == "Q01.2"
    require(record["window_ms"] == 150, "wrong observation window")
    require(record["hints"] == {"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "wrong hints")
    require(re.fullmatch("[0-9a-f]{64}", record["recorder_sha256"]), "invalid recorder digest")
    require(datetime.fromisoformat(record["captured_utc"]).tzinfo, "missing time zone")
    a, b = record["control"], record["configured"]
    for key in ("tmux", "term"):
        require(isinstance(a[key], str) and a[key] and a[key] == b[key], f"mismatched {key}")
        if extended:
            require(record["alternate"][key] == a[key], f"mismatched alternate {key}")
    for key in ("system", "release", "machine", "python"):
        require(isinstance(record[key], str) and record[key], f"missing {key}")
    control = observation(a, "default")
    configured = observation(b, "bg=#123456")
    # [LAW:verifiable-goals] A fixed answer can pass the original pair.
    readings = [configured]
    expected = ["1212/3434/5656"]
    if extended:
        readings.append(observation(record["alternate"], "bg=#abcdef"))
        expected.append("abab/cdcd/efef")
    if "unclassified bytes" in [control, *readings] or "silent" in readings:
        outcome = "inconclusive"
    elif control == "silent" and readings == expected:
        outcome = "observed contrast"
    else:
        outcome = "different observation"
    return (f"{revision[0]} / {revision[1]} / tmux {a['tmux']} / control {control} / "
            f"configured {', '.join(readings)} / {outcome}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 research/replay.py RECORD.json")
    try:
        print(replay(json.loads(Path(sys.argv[1]).read_text())))
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f"Invalid record: {error}") from error
