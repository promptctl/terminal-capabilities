"""Separate click callbacks, host decisions, PTY sizes and terminal cursor replies."""
import json
import sys
from pathlib import Path

TARGET = "https://example.org/study"


def check(test, message):
    if not test:
        raise ValueError(message)


def products(record):
    result = {}
    for name, host in record["hosts"].items():
        if "failure" in host:
            result[name] = {"excluded": host["failure"]}
            continue
        check(host["removed"] and host["shutdown"][0] == 0, "product exit")
        guest = host["guest"]
        check(guest["restored"] and guest["foreground"] and all(guest["tty"]), "terminal cleanup")
        frames = [host["before"], host["after"]]
        check(all(frame["marker"] > 0 for frame in frames), "missing visual stripe")
        sizes = [size for _, size in guest["sizes"]]
        check(all(frame["child"] in sizes for frame in frames), "unmatched process observation")
        result[name] = {"child": [frame["child"] for frame in frames],
                        "pixels": [frame["widget"] for frame in frames],
                        "cursor_control": guest["reply"] == "1b5b333b3752"}
    return result


def compare(run):
    check(not run["errors"] and run["disconnected"], "browser cleanup")
    check(run["environment"]["process"] == run["environment"]["require"] == "undefined", "node leak")
    cases = {}
    samples = {}
    for row in run["cases"]:
        key = row["history"], row["active"], row["route"]
        check(key not in cases, "duplicate case")
        sample = row["text"], row["widget"]
        check(sample == samples.setdefault(row["route"], sample), "changed bytes or geometry")
        text = row["widget"]["text"]
        columns = [0, text.index("there") + 2, text.rindex("]")]
        if row["route"] == "plain":
            columns.append(text.index("https") + 3)
        check(columns == [col for col, _ in row["clicks"]], "wrong cell")
        cases[key] = [hits for _, hits in row["clicks"]]
    check(len(cases) == 18, "missing click arm")
    result = {}
    for history in ("reuse", "move", "fresh"):
        for active in (True, False):
            direct = cases[history, active, "direct"]
            plain = cases[history, active, "plain"]
            escaped = cases[history, active, "formatter"]
            if history == "fresh":
                check(direct[1] == [dict(uri=TARGET, accepted=active)] and not any(plain),
                      "fresh surface controls")
            result[f"{history} / {'accept' if active else 'decline'}"] = dict(
                label=direct[1], plain=plain[1], escaped=escaped[1], url=plain[3],
                neighbours=direct[0] + direct[2])
    relay = run["relay"]
    check(relay["cleanup"]["restored"] and relay["status"] == 0, "relay cleanup")
    check([s["forward"] for s in relay["steps"]] == [True, False, True], "missing resize control")
    sizes = []
    last = 0
    for step in relay["steps"]:
        outbound, receipt = step["sent"], step["receiver"]
        cols, rows, w, h = step["widget"]
        check(last < outbound["ns"] < receipt["ns"] < relay["cleanup"]["ns"], "event order")
        last = receipt["ns"]
        check(bytes.fromhex(outbound["request"]) == b"\x1b[999;999H\x1b[6n"
              and receipt["received"] == step["reply"], "return path")
        sizes.append(dict(widget=step["widget"], pty=outbound["master"], writer=outbound["writer"],
                          reply_matches_widget=bytes.fromhex(step["reply"]) == f"\x1b[{rows};{cols}R".encode()))
    result["dimensions"] = sizes
    return result


if __name__ == "__main__":
    result = compare(json.loads(Path(sys.argv[1]).read_bytes()))
    if len(sys.argv) > 2:
        result["products"] = products(json.loads(Path(sys.argv[2]).read_bytes()))
    print(json.dumps(result, indent=2))
