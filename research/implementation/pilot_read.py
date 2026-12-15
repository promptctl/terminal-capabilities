"""M06.3 replay. No detector, host processes or browser are required."""
import json
from pathlib import Path
import sys

URL = "https://example.org/study"
QUERY = b"\x1b[6n"
REPLY = b"\x1b[4;1R"
MATRIX = {(flags, True, False, raw) for flags in ("TTP", "TPT", "PTP", "PPP") for raw in (True, False)}
MATRIX.update({("TTP", False, late, False) for late in (False, True)})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def frame(link):
    label = "\x1b]8;;" + URL + "\x07there\x1b]8;;\x07" if link else "there"
    return ("[" + label + "] " + URL + "|\r\n").encode()


def writer(fd, row, child):
    flags, forced = row["descriptors"], row["force"]
    sample = row["streams"][fd-1]
    source = child["writers"][fd-1]
    result = child["outcomes"][fd-1]
    tty = flags[fd] == "T"
    # [LAW:effects-at-boundaries] This fixture has just one slave. Only a pair of T descriptors shares it.
    paired = tty and flags[0] == "T"
    require(source["fd"] == fd and source["cli"] == source["interactive"], "explanations")
    advice = source["cli"]["advice"]
    require(advice["support"] == "supported" and source["cli"]["output"]["kind"] == child["streams"][fd],
            "writer evidence")
    reason = "links.forced" if forced else "links.available" if tty else "sink.redirected"
    require(advice["reasons"][0]["rule"] == reason, "wrong reason")
    decisions = [tty, tty or forced, tty or forced]
    require([a["kind"] == "use" for a in (source["auto"], advice["action"])] == decisions[:2], "link choice")
    application = b"".join(map(frame, decisions))
    require(bytes.fromhex(source["frame"]) == application, "incorrect application frame")
    require(bytes.fromhex(sample["hex"]) == application + (QUERY if paired else b""), "wire or unpaired query")
    if not tty:
        require(not sample["tail"], "additional pipe bytes")
    grid = sample["grid"]
    require(grid["grid"] == [80, 24] and grid["data"].encode() == (REPLY if paired else b""), "browser reply")
    require(len(grid["rows"]) == 3, "missing label")
    counts = []
    for cell in grid["rows"]:
        require(cell["text"] == "[there] " + URL + "|" and len(cell["links"]) == len(cell["text"]), "label")
        links = cell["links"]
        require(not any(links[:1] + links[6:]), "linked adjacent cell")
        counts.append(sum(target == URL for target in links[1:6]))
    pending = child["pending"][fd-1]
    if not paired:
        require(result.get("reason") == "unpaired" and not result["applied"] and not pending, "unpaired result")
    elif row["late"]:
        require(result["kind"] == "timeout" and result["possibleLateReply"] and not result["applied"] and
                pending == ["cursor"] and child["duration"] >= 250, "late attribution")
    else:
        require(result["applied"] and result["reply"] == {"kind": "cursor", "row": 4, "column": 1} and
                not pending and result["origin"] == "ordered", "prompt attribution")
    return dict(reason=reason, paired=paired, hits=counts, decision_matches=counts == [5 * d for d in decisions])


def read(record):
    require((record["question"], record["method"]) == ("Q06.1", "M06.3") and record["browser_exit"] == 0,
            "registration or browser cleanup")
    remaining = MATRIX.copy()
    results = []
    for row in record["trials"]:
        flags, child = row["descriptors"], row["child"]
        case = (flags, row["force"], row["late"], row["raw_launch"])
        require(case in remaining, "unexpected condition")
        remaining.remove(case)
        require(child["streams"] == ["tty" if c == "T" else "pipe" for c in flags], "descriptor mismatch")
        require(row["launch"] == row["during" if row["raw_launch"] else "initial"], "launch control")
        def configured(sample):
            values = list(sample)
            values[3] &= ~record["pending_mask"]
            return values
        require(configured(row["at_handoff"]) == configured(row["initial"]), "handoff flags")
        require(not row["final"] or configured(row["at_exit"]) == configured(row["initial"]), "exit flags")
        require(row["initial"] != row["during"] and row["app_unchanged"] and row["restored"] and row["cleanup"],
                "failed host control")
        require(0 < row["keys_ns"] <= row["handoff_ns"] <= row["released_ns"], "barrier order")
        streams = [writer(fd, row, child) for fd in (1, 2)]
        claims = sum(item["paired"] for item in streams)
        require(child["claims"] == claims and child["listenerCount"] == child.get("listeners", 1) == 1,
                "duplicate or missing input owner")
        require(child["active"] == child["timers"] == child["remaining"] == 0, "unclean input loop")
        expected = (REPLY if row["late"] else b"") + b"NEXT\n"
        require(bytes.fromhex(row["successor"]) == expected, "controller sent wrong successor input")
        raw = bytes.fromhex("".join(child["raw"]))
        keys, line = bytes(child["keys"]), bytes(child["line"])
        require(line.endswith(b"NEXT\n") and raw.endswith(line), "missing successor")
        require(QUERY not in bytes.fromhex(row["echo"]), "unexpected terminal query")
        results.append(dict(case=case, streams=streams, keys=keys.hex(), line=line.hex(), echo=row["echo"],
                            key_order=keys == b"ab" and raw[:-len(line)] == b"a" +
                            (REPLY if claims and not row["late"] else b"") + b"b",
                            line_intact=line == expected, exit_restored=row["final"]))
    require(not remaining, "missing comparisons")
    return results


if __name__ == "__main__":
    for trial in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(json.dumps(trial))
