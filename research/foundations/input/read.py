"""Trace cause and effect without using the public input hook as the sole witness."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from observe import children, require, stripe

PATHS = [f"{path}-{mode}" for path in ("direct", "ssh") for mode in ("normal", "early", "late", "stale")]


def trace(row):
    mode = row["mode"]
    before = mode in ("early", "stale")
    held = mode in ("late", "stale")
    events = {}
    times = {}
    streams = {"writer": bytearray(), "display": bytearray()}
    last = 0
    for ns, kind, value in row["events"]:
        require(ns >= last, "event order")
        last = ns
        raw = bytes.fromhex(value)
        if kind in streams:
            streams[kind].extend(raw)
            for needle, name in ((b"\x1b[?u", "query"), (b"Pick x", "frame"), (b"\x1b[?2026l", "end")):
                if needle in streams[kind]:
                    times.setdefault(kind + "_" + name, ns)
            continue
        require(kind not in events, "duplicate event")
        events[kind] = raw
        times[kind] = ns
    output = streams["writer"]
    require(output == streams["display"] and output.count(b"\x1b[?u") == output.count(b"Pick x") == 1,
            "incomplete or duplicated streams")
    require(times["spawn"] < times["writer_query"] <= times["display_query"] <= times["answer"]
            <= times["release"] and times["writer_frame"] <= times["display_end"], "dispatch order")
    require((times["ready"] < times["release"] if held else times["release"] < times["exit"])
            and times["exit"] < times["ready"] < times["ordinary"] < times["read"]
            and times["release"] < times["ordinary"], "handoff order")
    require(events["entry"] == events["answer"] == events["release"] == events["after"]
            and re.fullmatch(rb"\x1b\[\?\d+u", events["answer"]), "reply or restoration")
    require(("preload" in events) == before and (not before or (times["preload"] < times["spawn"]
            and events["preload"] == events["answer"])), "wrong preloaded input")
    require(row["next"] == {"canonical": True, "echo": True} and row["entry_echo"]
            and events["ordinary"] == b"NEXT\n" and events["read"].endswith(b"NEXT\n"), "successor")
    blank = row["blank"]
    stripe(blank, 80)
    require(blank["position"] is None and blank["light"] == [0]*18 and blank["end"] < times["spawn"],
            "dirty baseline")
    first = row["samples"][-1]
    stripe(first, 80)
    require(first["position"] and first["position"][0] == 3
            and list(map(bool, first["light"])) == [1, 1, 1, 1, 0, 1]
            and times["display_end"] <= first["start"] <= first["end"] < times["request-ctrl+a"], "paint")
    for key in ("ctrl+a", "x"):
        require(times["request-" + key] < times["host-" + key] <= times["send-" + key] < times["exit"]
                and events["host-" + key] == events["send-" + key] != b"", "key receipt")
    keys = row["app"]["keys"]
    require(row["exit"] == 0 and row["reset"] and row["next_visible"]
            and keys and keys[-1] == {"input": "x", "ctrl": False, "meta": False}, "ordinary key or cleanup")

    def ms(end, begin):
        return round((end - begin) / 1e6, 3)

    return dict(caller_ms=ms(times["writer_query"], times["spawn"]),
                outbound_ms=ms(times["display_query"], times["writer_query"]),
                host_ms=ms(times["answer"], times["display_query"]),
                delivery_ms=ms(times["release"], times["answer"]),
                frame_ms=ms(times["writer_frame"], times["spawn"]),
                paint_by_ms=ms(first["end"], times["spawn"]), grid=first["position"],
                modified=events["host-ctrl+a"].hex(), active=events["active"].hex(),
                hook=keys[:-1], successor=events["read"].hex(), echo=row["echo_visible"],
                pre_frame_echo=output.partition(b"Pick x")[0].count(b"^[[?0u"), stderr=row["stderr"])


def compare(run):
    result = {}
    fixture = None
    for path, row in children(run, PATHS):
        identity = (row["lock"], row["node"], row["fixture"], row["channel_sha256"])
        require(fixture is None or identity == fixture, "different application")
        fixture = identity
        require(row["warmup"]["reply"] == "1b5b333b3752" and row["mode"] == path.split("-")[1],
                "wrong schedule")
        if path.startswith("ssh-"):
            c = row["channel"]
            require(c["pty"] and c["closed"] and c["restored"] and c["slave"] == [80, 24], "server PTY")
        result[path] = trace(row)
    return result


if __name__ == "__main__":
    for path, result in compare(json.loads(Path(sys.argv[1]).read_bytes())).items():
        print(path, json.dumps(result))
