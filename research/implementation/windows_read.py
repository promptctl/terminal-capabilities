"""Reconstruct M13.8 from the retained hosts, independent writers and API replies."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / "foundations/wsl/E25.json").read_bytes())
REQUESTS = dict(cursor=b"\x1b[3;7H\x1b[6n", attributes=b"\x1b[c", size=b"\x1b[18t",
                unknown=b"\x1b]999;C8-control\x1b\\")
WINDOWS = {"windows-terminal": "windowsterminal.exe", "conemu": "conemu64.exe",
           "wezterm": "wezterm-gui.exe", "vscode": "code.exe"}


def check(value, reason):
    if not value:
        raise ValueError(reason)


def surface(image):
    # [LAW:parse-dont-validate] Reject measurements outside the sampled foreground window.
    width, height = image["size"]
    boxes = image["patches"]
    check(image["focused"] is True and width > 0 and height > 0 and 0 <= image["green"] <= width * height,
          "uncontrolled surface")
    area = 0
    for x, y, right, bottom in boxes:
        check(0 <= x < right <= width and 0 <= y < bottom <= height, "invalid box")
        area += (right-x)*(bottom-y)
    check(area <= image["green"], "invalid pixel count")
    if len(boxes) != 3:
        return None
    # [LAW:verifiable-goals] Recover spacing from the pixels alone before comparing with either API.
    a, b, c = sorted(boxes, key=lambda box: (box[1], box[0]))
    widths = [r-x for x, y, r, d in boxes]
    heights = [d-y for x, y, r, d in boxes]
    if (a[1] != b[1] or a[0] != c[0] or a[2] >= b[0] or a[3] >= c[1] or
            max(widths)-min(widths) > 1 or max(heights)-min(heights) > 1):
        return None
    col = sum(widths)/18
    row = sum(heights)/6
    return [round(8 + (b[0]-a[0])/col, 2), round(4 + (c[1]-a[1])/row, 2)]


def frame(writer):
    cols, rows = writer["grid"]
    data = bytes.fromhex(writer["bytes"])
    check(writer["sent"] == len(data) and cols >= 16 and rows >= 8, "incomplete writer")
    header, tail = b"\x1b[0m\x1b[2J\x1b[H\x1b[48;2;0;255;0m", b"\x1b[0m\x1b[H"
    check(data.startswith(header) and data.endswith(tail), "unexpected frame")
    content = data[len(header):-len(tail)]
    pattern = rb"\x1b\[(\d+);(\d+)H {6}"
    check(not re.sub(pattern, b"", content), "unexpected payload")
    bars = [(int(r), int(c)) for r, c in re.findall(pattern, content)]
    check(bars == [(2, 2), (3, 2), (2, cols-6), (3, cols-6), (rows-2, 2), (rows-1, 2)],
          "unpaired marker positions")
    return writer["grid"]


def sample(item, view):
    check(item["grid"] == item["final"] and item["foreground"] is not False, "unstable sample")
    answers = {}
    # [LAW:verifiable-goals] A fast first reply does not account for the rest of the recorded interval.
    for name, request in REQUESTS.items():
        reply = item["probes"][name]
        check(bytes.fromhex(reply["request"]) == request and reply["sent"] == len(request)
              and reply["elapsed_ns"] >= 250_000_000, "incomplete query")
        answers[name] = reply["response"]
    raw = answers["size"]
    report = re.fullmatch(rb"\x1b\[8;(\d+);(\d+)t", bytes.fromhex(raw)) if raw != "excluded" else None
    return dict(grid=item["grid"], writer=frame(item["writer"]), mapping=item["mapping"], window=view["size"],
                pixels=surface(view), replies=answers, report=[int(report[2]), int(report[1])] if report else None,
                controlled=answers["cursor"] == "1b5b333b3752" and not answers["unknown"])


def observe(row, record):
    case, app, target = row["case"], row["app"], row["target"]
    linux = target == "wsl"
    check(case == app + "-" + target and target in ("native", "wsl"), "case identity")
    host = row.get("host", {})
    child = row.get("child", {})
    if app != "console":
        package = record["packages"][app]
        original = BASE["frontend_packages"][app]
        check(package["status"] == "available" and package["version"] == row["version"] == original["version"]
              and package["sha256"] == original["package_sha256"], "unmatched package")
    # [LAW:parse-dont-validate] Even a failed window can supply a separately paired console lookup.
    if child and host:
        check(all(host[k] == row[k] for k in ("app", "target", "case", "version")) and child["case"] == case
              and child["sha256"] == record["digests"]["child.py"], "unpaired record")
    if host.get("done") is not True or "failure" in child or "failure" in row:
        result = dict(incomplete=host.get("stage") or row["stage"], child_failure=child.get("failure"),
                      ready=host.get("ready", False), error=host.get("error") or row.get("failure"))
        if (app == "console" and not linux and result["ready"] and host.get("child_launched") and
                host.get("closed") and not host["forced"] and child.get("restored") and
                child["system"] == "Windows" and child["before"] == child["after"]):
            result.update(mapping=child.get("initial_mapping"), servers=host.get("console_children"))
        return result
    win = host["window"]
    check(host["ready"] is True and win["match"] is True and win["candidates"] == 1 and
          (app == "console" or win["launcher_owner"] is True) and
          (win["marker"] if app == "console" else win["owner"].lower() == WINDOWS[app]), "wrong serving window")
    if linux:
        wsl = record["wsl"]
        check(wsl["stage"] == "verified" and wsl["v2"] is True and wsl["release"] == "24.04"
              and wsl["sha256"] == BASE["wsl"]["install_digest_sha256"] and record["cleanup"]["unregistered"] is True,
              "unverified distribution")
    check(child["tty"] == [True]*3 and child["system"] == ("Linux" if linux else "Windows") and
          child["wsl"] is linux and (child["foreground"] if linux else host.get("child_launched")) is True, "wrong child")
    if linux:
        check(all(item["foreground"] is True for item in child["samples"]), "foreground changed")
    if app == "vscode":
        editor = row["editor"]
        check(editor["version"] == row["version"] and editor["desktop"] and editor["authority"] and editor["processMatched"] and editor["active"] and
              editor["count"] == 1 and editor["closed"] and editor["exit"] == 0 and
              editor["remoteName"] == ("wsl" if linux else None) and (not linux or child["remote_server_ancestor"]),
              "unpaired editor")
        if linux:
            check(row["extension"]["stage"] == "installed" and row["extension"]["id"] == "ms-vscode-remote.remote-wsl",
                  "unverified editor extension")
    if not (child["restored"] is True and child["after"] == child["before"] and host["closed"] is True and host["forced"] is False
            and host["exit"] == 0 and row["observer_exit"] == 0):
        return dict(incomplete="cleanup")
    if host.get("sent") != "78" or child.get("key") != "78":
        return dict(incomplete="key control", received=child.get("key"))
    first, second = child["samples"]
    visits = [sample(first, host["first"]), sample(second, host["second"])]
    check(host["resize"]["applied"] is True, "missing resize")
    # [LAW:verifiable-goals] Failed paint controls leave the writer's measurements available.
    baseline = host["blank"]
    if not baseline["focused"] or baseline["patches"] or baseline["size"] != visits[0]["window"]:
        for visit in visits:
            visit["pixels"] = None
    return dict(owner=win["owner"], modes=child["active"], samples=visits, key_received=True,
                resized=visits[0]["window"] != visits[1]["window"], servers=host.get("console_children"))


def read(record):
    check(record["question"] == "Q13.1" and record["method"] in ("M13.8", "M13.8b"), "wrong registration")
    if not record["cleanup"].get("removed"):
        return {"pilot": dict(incomplete="scratch cleanup", cases={
            row["case"]: row.get("host", {}).get("stage", row["stage"]) for row in record["cases"]})}
    results = {}
    for row in record["cases"]:
        check(row["case"] not in results, "duplicate case")
        results[row["case"]] = observe(row, record)
    expected = {"console-native"} | {app + "-" + mode for app in WINDOWS for mode in ("native", "wsl")}
    for key in expected - results.keys():
        results[key] = dict(incomplete="unattempted")
    return results


if __name__ == "__main__":
    for path in sys.argv[1:]:
        for name, result in read(json.loads(Path(path).read_bytes())).items():
            print(name, json.dumps(result, sort_keys=True))
