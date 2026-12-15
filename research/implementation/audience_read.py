"""Read M08.3 without any installed detector or live PTY."""
import json
from pathlib import Path
import subprocess
import sys

URL = "https://example.org/study"
LINK = "[\x1b]8;;" + URL + "\x07there\x1b]8;;\x07]END"
PLAIN = "[there]END"
GRID = Path(__file__).resolve().parents[1] / "foundations/transport/grid.mjs"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def replay(stream):
    # [LAW:verifiable-goals] Reinterpret a complete client history without consulting product advice.
    request = json.dumps(dict(hex=stream["hex"], inspectGrid=True)) + "\n"
    observed = subprocess.check_output(["node", GRID], input=request, text=True, timeout=5)
    require(json.loads(observed) == stream["parser"], "grid replay differs from recorded endpoint")


def effect(label, row):
    links = label["links"]
    require((label["row"], label["col"]) == (row, 3) and len(links) == 7, "missing label")
    require(links[0] is None and links[-1] is None, "adjacent control linked")
    require(all(value is None or isinstance(value, str) for value in links), "invalid URI")
    return dict(exact=links.count(URL), other=sum(v not in (None, URL) for v in links))


def read(record):
    require((record["question"], record["method"]) == ("Q08.1", "M08.3"), "wrong registration")
    paths = [("direct", "A"), ("screen", "A"), ("tmux", "A"), ("tmux", "AB")]
    results = []
    for trial, (kind, names) in zip(record["trials"], paths, strict=True):
        require(trial["kind"] == kind and trial["elapsed_ns"] > 0, "wrong trial")
        require(trial["writer_unchanged"] and trial["writer"]["grid"] == [80, 24], "writer state")
        require(all(set(trial[k]) == set(names) for k in ("members", "observed", "teardown")), "membership")
        report = trial["report"]
        require(report["readers"] == 0 and report["elapsed_ms"] > 0, "reader or timing")
        require([c["recipient"] for c in report["clients"]] == list(names), "wrong recipient")
        chosen = report["common"]["action"]
        require(chosen in ("native", "text"), "unexpected action")
        row = (LINK if chosen == "native" else PLAIN) + " " + URL
        expected = "\x1b[H\x1b[2JCLI" + row + "\x1b[2;1HAPP" + row + "\x1b[3;1HREF" + LINK + "\x1b[4;1HFINISH"
        require(bytes.fromhex(report["frame"]) == expected.encode(), "wrong emitted frame")
        for client in report["clients"]:
            key = client["recipient"]
            member = trial["members"][key]
            require(member["grid"] == [80, 24], "wrong client grid")
            hops = client["path"]["hops"]
            require([h["kind"] for h in hops] == ([] if kind == "direct" else [kind]), "wrong path")
            if kind == "tmux":
                require(("hyperlinks" in member["features"]) == hops[0]["hyperlinks"] == (key == "A"),
                        "missing feature contrast")
            cleanup = trial["teardown"][key]
            require(cleanup["exit"] == 0 and cleanup["restored"] and cleanup["changed"] in ([], [3])
                    and cleanup["lflag_delta"] in (0, record["pendin"]), "client teardown")
            stream = trial["observed"][key]
            raw = bytes.fromhex(stream["hex"])
            require(stream["elapsed_ns"] > 0 and b"FINISH" in raw and
                    raw.count(b"]END " + URL.encode()) == 2, "missing boundary or visible destinations")
            grid = stream["parser"]["grid"]
            require(grid["size"] == [80, 24] and len(grid["labels"]) == 3, "incomplete grid")
            cli, app, reference = [effect(label, i) for i, label in enumerate(grid["labels"])]
            require(kind != "direct" or reference["exact"] == 5, "missing direct positive")
            # [LAW:behavior-not-structure] Changed link effects and conflicting advice remain observable.
            results.append(dict(kind=kind, audience=names, client=key, common=chosen,
                                cli=cli, app=app, reference=reference,
                                delivery=client["cli"]["delivery"],
                                agreement=client["cli"] == client["session"] and
                                client["check"] == client["cli"]["action"]))
    return results


if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_bytes())
    for result in read(record):
        print(json.dumps(result))
    if sys.argv[2:] == ["--replay"]:
        for trial in record["trials"]:
            for stream in trial["observed"].values():
                replay(stream)
