"""Compare process, grid and click evidence. Reject any unpaired successful arm."""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from observe import require

URI = "https://example.org/study"
LABEL = b"\x1b[2J\x1b[H[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\]END"
QUERY = b"\x1b[3;7H\x1b[6n"
PATHS = {"direct", "ssh-pty", "ssh-pipe", "tmux", "screen", "tmux-screen", "screen-tmux", "zellij"}


def container(run):
    result = []
    require(run["removed"] and [m["installed"] for m in run["measurements"]] == [False, True],
            "container pair")
    for item in run["measurements"]:
        require(item["removed"] and item["exit"] == item["stderr_bytes"] == 0, "container cleanup")
        data = bytes.fromhex(item["output"]).replace(b"\r\n", b"\n")
        require(data.endswith(LABEL[7:] + b"\n"), "missing independent container control")
        lines = data.split(b"\n")
        require(lines[0] == b"term=study-xterm tty=yes" and lines[1] == (
            b"description=0" if item["installed"] else b"description=1"), "container description")
        result.append(lines[2:-2])
    return result


def compare_case(name, run, clicks):
    require(run["removed"] and run["exit"] == run["parser_exit"] == 0, "client cleanup")
    if "tmux" in name:
        require(run["no_session"], "tmux cleanup")
    if "screen" in name:
        require(run["screen_closed"], "Screen cleanup")
    if name == "zellij":
        require(run["socket_seen"] and run["socket_closed"], "Zellij cleanup")
    if name.startswith("ssh-"):
        channel = run["channel"]
        require(channel["closed"] and channel["pty"] == (name == "ssh-pty"), "channel")
        if channel["pty"]:
            require(channel["restored"] and channel["slave"] == [80, 24], "server PTY")
        else:
            require(channel["term"] is None and not run["stderr_bytes"], "pipe")
    writer = run["writer"]
    if name != "ssh-pipe":
        require(writer["restored"], "writer cleanup")
    expected = ["initial", "split", "joined", "resize"] if name == "tmux" else ["initial", "resize"]
    require([frame["stage"] for frame in run["frames"]] == expected, "stage order")
    rows = []
    for i, (step, frame, click) in enumerate(zip(writer["stages"], run["frames"], clicks, strict=True)):
        require(bytes.fromhex(step["request"]) == (LABEL if i == 0 else b"") + QUERY, "writer frame")
        require(step["sent"] < step["end"] and all(step["sent"] <= ns <= step["end"]
                for ns, _ in step["received"]), "reply interval")
        response = b"".join(bytes.fromhex(b) for _, b in step["received"])
        require(re.fullmatch(rb"(?:\x1b\[\d+;\d+R)?", response), "unexpected response")
        events = frame["events"]
        raw = b"".join(bytes.fromhex(e["data"]) for e in events)
        emitted = [b for e in events for b in e["replies"]]
        grid = frame["grid"]
        require(grid["size"] == ([92, 28] if frame["stage"] == "resize" else [80, 24]), "outer size")
        require(len(grid["labels"]) == 1, "missing grid label")
        label, = grid["labels"]
        sample = click["sample"]
        require(click["stage"] == frame["stage"] and
                (sample["row"], sample["col"]) == (label["row"], label["col"]), "different browser cell")
        require([n for n, _ in click["clicks"]] == [0, 3, 6], "missing neighbour")
        left, middle, right = [hits for _, hits in click["clicks"]]
        scope = label["links"]
        require(len(scope) == 7, "missing cells")
        link = "scoped" if scope == [None] + [URI]*5 + [None] else "other" if any(scope) else "absent"
        if name == "direct":
            require(URI.encode() in raw or i > 0, "direct wire")
            require(link == "scoped" and middle == [URI] and not (left or right)
                    and response == b"\x1b[3;7R" and response.hex() in emitted, "direct control")
        rows.append(dict(stage=frame["stage"], outer=grid["size"], client=frame["client"],
                         pane=frame.get("pane"), writer=step["writer"], ctty=step["ctty"],
                         wire=URI.encode() in raw, row=label["row"], link=link, label=middle,
                         neighbours=left + right, grid_response=response.hex() in emitted,
                         response=response.hex()))
    return rows


def compare(runs, browser):
    require(browser["disconnected"] and not browser["errors"], "browser errors")
    result = {}
    for run in runs:
        require(run["engine"] == browser["engine"], "different engine releases")
        for name, case in run["cases"].items():
            if "failure" in case:
                continue
            require(name not in result, "duplicate successful path")
            result[name] = compare_case(name, case, browser["receivers"][name])
    require(set(result) == set(browser["receivers"]) == PATHS, "missing path")
    return result


def load(paths, activation):
    data = [Path(p).read_bytes() for p in paths]
    browser = json.loads(Path(activation).read_bytes())
    require([hashlib.sha256(b).hexdigest() for b in data] == browser["sources"], "wrong replay input")
    return compare([json.loads(b) for b in data], browser)


if __name__ == "__main__":
    print("container", container(json.loads(Path(sys.argv[1]).read_bytes())))
    for name, rows in load(sys.argv[3:], sys.argv[2]).items():
        print(name, json.dumps(rows))
