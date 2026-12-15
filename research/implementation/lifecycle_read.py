"""M15.2 · Follow synthetic shell events through the selected prompt and displayed status."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1] / "foundations"
COMMANDS = [("good", "ALPHA", 0), ("bad", "BETA", 7), ("unknown", "GAMMA", 7)]
LINES = ["STUDY> good", "ALPHA", "STUDY> bad", "BETA", "STUDY> unknown", "GAMMA", "STUDY>", "", "", ""]
CWD = "\x1b]7;file://study.invalid/CWD_PRIVATE_E71\x07"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stimulus(protocol, variant, observer):
    copies = 2 if variant == "duplicate" else 1
    if variant == "ordinary" or (variant == "nested" and observer == "host"):
        copies = 0

    def mark(value):
        return f"\x1b]{protocol};{value}\x07" * copies

    prompt = mark("A") + "STUDY> " + mark("B")
    prefix = "" if variant in ("withheld", "ordinary") else CWD
    text = prefix
    for (command, output, _), status in zip(COMMANDS, ("D;0", "D;7", "D")):
        text += prompt + command + "\r\n" + mark("C") + output + "\r\n" + mark(status)
    return (text + prompt).encode().hex()


def observe(row, protocol, variant, observer):
    require(row["input_hex"] == stimulus(protocol, variant, observer), "wrong frame")
    require(row["grid"] == [48, 10] and row["disposed"], "grid or disposal")
    require(row["initial"] == dict(selection="", position=None, rows=[""]*10), "dirty baseline")
    require(row["screen"] == dict(selection="", position=None, rows=LINES), "lost ordinary output")
    require(row["diagnostics"] in ({"directory": "absent"}, {"directory": "provided"}), "directory disclosure")
    require(len(row["jumps"]) == 3, "missing navigation")
    selections = []
    last = 0
    for jump in row["jumps"]:
        require(last < jump["ms"] < row["elapsed_ms"], "navigation order")
        last = jump["ms"]
        start = jump["start"]
        if start is None:
            require(not jump["text"] and not jump["status"], "selection without a prompt")
            selections.append(None)
            continue
        index = start["y"]
        require(start["x"] == 0 and 0 <= index < len(LINES) and LINES[index] == jump["text"], "selection position")
        value = jump["status"]
        require(value == "unknown" or value.isdecimal(), "malformed status")
        selections.append([index, jump["text"], value])
    marks = [event[1] for event in row["events"]]
    require(all(p == protocol and 0 <= x < 48 and 0 <= y < 10 for p, _, x, y in row["events"]), "event origin")
    if variant == "direct":
        require(selections[-1] == [0, "STUDY> good", "0"], "working navigation control")
    return dict(marks=len(marks), prompts=marks.count("A"), inputs=marks.count("B"), outputs=marks.count("C"),
                ends=[m for m in marks if m.startswith("D")], selections=selections, **row["diagnostics"])


def read(record):
    require(record["method"] == "M15.2" and record["question"] == "Q15.1"
            and record["engine"] == "6.0.0" and record["disconnected"] and not record["errors"], "observer")
    for field, file in (("recorder", "shell/adopt.mjs"), ("harness", "chrome.mjs"), ("lock", "package-lock.json")):
        require(record[field + "_sha256"] == sha256((ROOT / file).read_bytes()).hexdigest(), "instrument")
    require(record["commands"] == [dict(name=n, output=o, status=s, signal=None, error="")
                                   for n, o, s in COMMANDS], "independent shell exits")
    cases = [(None, "ordinary")] + [(p, v) for p in (133, 633) for v in ("direct", "duplicate", "withheld", "nested")]
    require([(t["protocol"], t["variant"]) for t in record["trials"]] == cases, "missing case")
    results = {}
    for trial in record["trials"]:
        protocol, variant = trial["protocol"], trial["variant"]
        require(("pane" in trial) == (variant == "nested"), "missing pane")
        for observer in ("host", "pane") if variant == "nested" else ("host",):
            key = f"{protocol or 'text'}/{variant}/{observer}"
            results[key] = observe(trial[observer], protocol, variant, observer)
    return results


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes()))))
