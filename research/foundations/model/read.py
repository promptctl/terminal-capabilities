"""Compare predictions from partial observations. No terminal or collector needed."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from browser.read import compare as browser_cases
from clipboard.read import compare as clipboard_cases


def require(test, reason):
    if not test:
        raise ValueError(reason)


def contrast(a, b, owner, fact):
    """Each observation is (coarse input, additional observation, witnessed outcome)."""
    require(a[0] == b[0], f"unmatched control for {fact}")
    # [LAW:verifiable-goals] A perfectly informative observer can still be useless to the caller.
    return {"possible": [a[2]] if a[2] == b[2] else [a[2], b[2]],
            "distinction": fact, "observer": owner,
            "separates": a[1] != b[1] and a[2] != b[2]}


def sink(case, name, kind):
    row = case["sinks"][name]
    require(row["kind"] == kind and row["eof"] and case["removed"]
            and row["bytes"] == len(row["utf8"].encode()) and row["replacements"] == 0,
            "incomplete sink")
    return row["utf8"]


def document(case, name):
    request = case["request"].copy()
    route = request.pop("route")
    require(case["exit"] == 1, "expected the missing dependency")
    text = sink(case, name, "pipe")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        outcome = "invalid JSON"
    else:
        require(parsed["dependencies"]["tc-absent"]["missing"], "wrong document")
        outcome = "valid JSON"
    return request, route, outcome


def writer(case):
    request = case["request"].copy()
    used = request.pop("writer")
    report = json.loads(sink(case, "stdout", "pipe"))
    text = sink(case, "stderr", "pty")
    require(case["exit"] == 0 and report["writer"] == used
            and report["message"] == request["message"] and report["tty"] == [False, True]
            and "dependency help" in text, "different diagnostic")
    message = request["message"]
    return (request, report["enabled"], report["level"]), used, (
        "framed" if message in text else
        "escaped" if message.replace("\x1b", "^[") in text else "other")


def clients(events):
    membership, wipe, show = events
    require(membership["same_pane"] and membership["ns"] < wipe["ns"] < show["ns"]
            and wipe["label"] == "WIPETWO" and show["label"] == "SHOWTWO"
            and b"https://example.org\x07there" in bytes.fromhex(show["sent"]), "wrong pane frame")

    def delivery(name):
        client = membership["clients"][name]
        for event in (wipe, show):
            data = bytes.fromhex(event["clients"][name]["hex"])
            require(event["label"].encode() in data, "missing redraw delimiter")
        require(b"there" in data, "missing control text")
        linked = b";https://example.org\x1b\\there\x1b]8;;\x1b\\" in data and b"\x1b]8;" in data
        return (client["term"], client["grid"]), "hyperlinks" in client["features"], (
            "target on wire" if linked else "no matching target")

    return contrast(delivery("A"), delivery("B"), "multiplexer", "client hyperlink feature")


def frame(build, call):
    require(call["exit"] == 0 and call["settings_unchanged"]
            and call["call_ns"] <= call["return_ns"] < call["frame_ns"] < call["close_ns"]
            and call["open_ns"] < call["frame_ns"], "invalid frame interval or cleanup")
    remaining = b"".join(bytes.fromhex(h) for _, h in call["remaining"])
    return build, call["open_ns"] < call["call_ns"], (
        call["result"].split()[0], b"\x1b[?0u" in remaining)


def ordered(events):
    require(all(x[0] <= y[0] for x, y in zip(events, events[1:])), "event order")
    return {kind: bytes.fromhex(data) for _, kind, data in events
            if isinstance(data, str) and kind != "output"}


def echo(case):
    events = case["events"]
    stream = ordered(events)
    require(case["restored"] and case["exit"] == 0 and len(set(case["lflags"])) == 1
            and stream["response"] == stream["release"] == b"\x1b[?0u"
            and stream["entry"] == stream["after"] and stream["key"] == b"x", "echo controls")
    release, = [t for t, kind, _ in events if kind == "release"]
    data = b"".join(bytes.fromhex(v) for t, k, v in events if k == "output" and t > release)
    before, marker, _ = data.partition(b"\x1b[?2026h")
    require(marker, "no frame start")
    flags = case["lflags"][0]
    return ((case["app"], stream["release"], flags & ~case["echo_mask"]),
            bool(flags & case["echo_mask"]), before.decode("ascii"))


def editor(case, prior):
    stream = ordered(case["events"])
    enable = b"\x1b[?2004h"
    expected = stream["editor"].replace(enable, b"") if case["suppress"] else stream["editor"]
    require(stream["prior"] == prior and case["mode"] == "withhold" and case["action"] == "accept"
            and case["exit"] == case["owner_exit"] == 0 and case["foreground"] and case["restored"]
            and enable in stream["editor"] and stream["sent"] == expected
            and b"A\x01B" in stream["input"], "unmatched editor handoff")
    return (prior, stream["editor"], case["prior_replies"]), stream["sent"], case["value"]


def history(events):
    observed = ordered(events)
    names = [k for _, k, _ in events]
    label, = [k for k in names if k in ("release.1", "release.2")]
    require([v for _, k, v in events if k == "acquired"] == [1, 2]
            and names.index("cancel") < names.index("retired") < names.index(label) < names.index("read")
            and observed["read"] == observed[label] and b"\x1b[200~" in observed["read"]
            and events[-2][1:] == ["restored", True] and names[-1] == "closed", "bad ownership trace")
    # Controller release labels are deliberately absent from both caller projections.
    return ((observed["query"], observed["read"]),
            [(k, v) for _, k, v in events if k in ("acquired", "prefix", "query", "cancel", "read")],
            label)


def compare(record):
    data = record["slices"]
    require(record["sources"].keys() == data.keys()
            and data["E20"]["source_sha256"] == record["sources"]["E16"], "unmatched source")
    cli = data["E15"]
    single, shared = cli["pipes/missing"], cli["merged/missing"]
    report = sink(single, "stdout", "pipe")
    merged = sink(shared, "merged", "pipe")
    require(report in merged and merged.replace(report, "", 1) == sink(single, "stderr", "pipe"),
            "different reports or diagnostics")
    comparisons = {
        "E15 machine": contrast(document(single, "stdout"), document(shared, "merged"),
                                "launcher", "sink overlap"),
        "E15 link": contrast(writer(cli["direct"]), writer(cli["display/auto"]),
                             "writer", "formatter"),
        "E14 clients": clients(data["E14"]),
        "E11 attribution": contrast(history(data["E11"]["held"]), history(data["E11"]["fresh"]),
                                    "successor", "available input history"),
    }
    require(len({run["build"] for run in data["E17"]}) == 2, "missing paired build")
    for run in data["E17"]:
        build, calls = run["build"], run["calls"]
        comparisons["E17 " + build] = contrast(
            frame(build, calls["before"]), frame(build, calls["inside"]), "renderer", "open frame")
    require(all(data["E19"][k] == v for k, v in data["E18"].items()), "changed app or host")
    child = data["E19"]["child"]
    require(child["restored"], "unrestored host")
    comparisons["E19 output"] = contrast(echo(child["cases"]["echo"]), echo(child["cases"]["quiet"]),
                                         "PTY owner", "echo at delivery")
    past = {}
    for row in data["E16"]:
        exit_event, ready, read, cleanup = row["events"]
        require(exit_event["status"] == cleanup["owner_exit"] == 0 and ready["raw"]
                and ready["foreground"] and not ready["flush"] and cleanup["restored"], "picker controls")
        past[row["mode"]] = bytes.fromhex(read["hex"])
    require(past["set"] == b"\x1b[200~" + past["withhold"] + b"\x1b[201~", "paste controls")
    a, b = data["E20"]["cases"]
    comparisons["E16/E20 edit"] = contrast(editor(a, past["withhold"]), editor(b, past["withhold"]),
                                          "relay", "editor enable delivered")
    return comparisons


def embedded(browser, clipboard):
    # Re-run the primary controls before projecting anything away.
    browser_cases(browser)
    clipboard_cases(clipboard)
    handlers = {}
    for row in browser["cases"]:
        if row["route"] == "direct" and not row["active"]:
            col, callbacks = row["clicks"][1]
            fixed = browser["engine"], row["text"], row["widget"], row["active"], col
            handlers[row["history"]] = fixed, row["history"], callbacks
    policies = {}
    for row in clipboard["results"]:
        if row["operation"] == "write":
            fixed = clipboard["engine"], clipboard["addon"], row["operation"], row["responses"]
            policies[row["policy"]] = fixed, row["policy"], row["provider"]
    return {
        "E26 link": contrast(handlers["reuse"], handlers["move"], "widget",
                             "pointer crossed a row after handler replacement"),
        "E32 write": contrast(policies["both"], policies["read-only"], "provider", "write grant"),
    }


if __name__ == "__main__":
    pairs = compare(json.loads(Path(sys.argv[1]).read_bytes()))
    if len(sys.argv) > 2:
        pairs.update(embedded(*(json.loads(Path(p).read_bytes()) for p in sys.argv[2:])))
    print(json.dumps(pairs, indent=2))
