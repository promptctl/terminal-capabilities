"""Interpret retained M06.2 bytes without launching the measured consumer."""
import json
from pathlib import Path
import sys


KEYS = {"keyboard", "attributes"}
QUERIES = bytes.fromhex("1b5b3f751b5b63")


def read(record):
    if (record["question"], record["method"]) != ("Q06.1", "M06.2"):
        raise ValueError("wrong registration")
    if len(record["trials"]) != 3:
        raise ValueError("incomplete pair and controls")
    results = []
    seen = set()
    for trial in record["trials"]:
        condition = (trial["echo"], trial["replies"])
        if condition in seen or condition not in {(True, True), (False, True), (True, False)}:
            raise ValueError("duplicate or unregistered condition")
        seen.add(condition)
        child = trial["child"]
        if trial["queries"] != QUERIES.hex() or not trial["termios_restored"]:
            raise ValueError("failed query or termios control")
        raw_flags, after = trial["lflag_raw"], trial["lflag_after"]
        echo_mask, canon_mask = trial["echo_mask"], trial["canonical_mask"]
        before, handoff = trial["lflag_before"], trial["lflag_handoff"]
        pending = trial["pending_mask"]
        if raw_flags & (echo_mask | canon_mask) or not before & echo_mask:
            raise ValueError("wrong initial flags")
        if not handoff & canon_mask or bool(handoff & echo_mask) is not trial["echo"]:
            raise ValueError("canonical or echo restoration control failed")
        if (after ^ before) & ~pending or (handoff ^ before) & ~(pending | echo_mask | canon_mask):
            raise ValueError("unrelated terminal flags changed")
        if (trial["rows"], trial["cols"]) != (24, 80):
            raise ValueError("wrong terminal dimensions")
        if set(child["timedOut"]) != KEYS or set(child["skipped"]) != KEYS:
            raise ValueError("late-reply or successor-skip control failed")
        if child["claimed"] or not child["paired"]:
            raise ValueError("ownership or PTY pairing control failed")
        if not 40 <= child["elapsedMs"] < 2000:
            raise ValueError("deadline control failed")
        stimulus = bytes.fromhex(trial["stimulus"])
        line = bytes.fromhex(child["line"])
        expected = (b"\x1b[?0u\x1b[?1;2c" if trial["replies"] else b"") + b"NEXT\n"
        if stimulus != expected or not line.endswith(b"NEXT\n"):
            raise ValueError("missing canonical line boundary")
        submitted = stimulus[:-1]
        line_observation = "same" if line[:-1] == submitted else "changed-valid-line"
        master = bytes.fromhex(trial["master"])
        if b"\x1b[?u" in master or b"\x1b[c" in master:
            raise ValueError("second query at handoff")
        echo_observation = "bytes" if master else "silent"
        results.append({"echo": trial["echo"], "replies": trial["replies"],
                        "line": line.hex(), "line_observation": line_observation,
                        "master": master.hex(), "echo_observation": echo_observation,
                        "elapsed_ms": child["elapsedMs"]})
    if seen != {(True, True), (False, True), (True, False)}:
        raise ValueError("missing registered condition")
    return results


if __name__ == "__main__":
    for result in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(json.dumps(result, sort_keys=True))
