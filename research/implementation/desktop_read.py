"""Replay the M13.6 desktop arms offline. Keep independent controls separate."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from foundations.linux.read import check_probe, require, valid_hex


def swatches(image):
    if "size" not in image:
        return None
    width, height = image["size"]
    for colour in ("blue", "gold"):
        count, box = image[colour]["count"], image[colour]["bounds"]
        require(0 <= count <= width * height, "pixel count")
        if count:
            x, y, end_x, end_y = box
            require(0 <= x < end_x <= width and 0 <= y < end_y <= height and
                    count <= (end_x - x) * (end_y - y), "raster bounds")
        else:
            require(box is None, "absent patch has bounds")
    return [image[key]["count"] for key in ("blue", "gold")]


def read(record):
    require((record["question"], record["method"]) == ("Q13.1", "M13.6"), "wrong registration")
    require(record["wm"] and record["compositor"] and record["still_composited"] and record["desktop_closed"],
            "missing composited desktop")
    packages = record["packages"]
    apps = {"gnome-terminal", "konsole", "kitty", "alacritty"}
    if record["runner"] == "ubuntu26":
        apps.add("ptyxis")
    require(record["runner"] in {"ubuntu24", "ubuntu26"} and apps <= packages.keys(), "missing host version")
    expected = {a + "-" + layer for a in apps for layer in ("direct", "tmux")} | {"kitty-direct-pixels"}
    if record.get("settled"):
        expected = {a + "-direct" for a in ("gnome-terminal", "kitty", "ptyxis") if a in packages}
    child_source = hashlib.sha256((ROOT / "foundations/linux/probe.py").read_bytes()).hexdigest()
    results = {}
    for row in record["trials"]:
        name = row["case"]
        require(name in expected and name.split("-pixels")[0] == row["app"] + "-" + row["layer"], "unexpected trial")
        expected.remove(name)
        visit = results[name] = dict(ready=row["ready"], windows=row["new_windows"], exit=row["exit"])
        child = row.get("child")
        if not child:
            visit["incomplete"] = "no child record"
            continue
        require(child["collector_sha256"] == child_source, "child source changed")
        control = check_probe(child, row["app"], name)
        visit["issues"] = control["problems"]
        # [LAW:parse-dont-validate] A failed run can preserve raw bytes without granting them to a host.
        if not (row["closed"] and row["exit"] == 0 and (row["layer"] == "direct" or not row["pane_remaining"])
                and control["termios_restored"] and child["cleanup"]["status"] == "completed"
                and child["child_exit"]["status"] == "completed"):
            visit["incomplete"] = "failed cleanup"
            continue
        if not row["ready"] or row["new_windows"] != 1 or "before" not in row:
            visit["incomplete"] = "unpaired window"
            continue
        early = child["queries"]["cursor_position"]
        require(early["stimulus_hex"] == "1b5b366e", "wrong startup request")
        visit.update(cursor=early["response_hex"], cursor_valid=control["positive_query_control"],
                     before=child["controlling_tty_cells_before"], after=child["controlling_tty_cells_after"])
        # [LAW:verifiable-goals] Missing pixels cannot invalidate an independently observed cursor reply.
        visit.update(title=row["exact_title"], contains=row["contains_marker"],
                     client=swatches(row.get("client", {})), composite=swatches(row.get("composite", {})))
        if record.get("aligned") and "absolute" in row:
            origin, original = row["absolute"], row["before"]
            visit["displacement"] = [original[k] - origin[k] for k in ("x", "y")]
            visit["aligned"] = swatches(row.get("aligned", {}))
            if visit["aligned"] is not None and visit["client"] is not None:
                visit["match"] = row["client"] == row["aligned"]
        if row.get("focused") and row.get("sent") == "78" and control["ordinary_input_status"] == "observed":
            visit["input"] = child["ordinary_input"]["response_hex"]
        else:
            visit["incomplete"] = "missing focus or input stimulus"
        if record.get("settled"):
            pair = child["settled"]
            request = pair["cpr"]
            require(request["stimulus_hex"] == "1b5b333b37481b5b366e", "wrong second request")
            answer = valid_hex(request["response_hex"], "later cursor")
            require(request["status"] == ("observed" if answer else "silent") and
                    request["elapsed_ns"] >= 250_000_000, "failed second read")
            if not (pair["restored"] and pair["foreground"] and visit.get("input") == "78" and
                    visit["before"] and visit["after"] and visit["before"] != visit["after"] and
                    child["resize_observation"]["status"] == "observed"):
                visit["incomplete"] = "failed later cursor control"
            else:
                visit["later"] = request["response_hex"]
                visit["exact"] = answer == b"\x1b[3;7R"
    require(not expected, "missing desktop trials")
    return results


if __name__ == "__main__":
    for path in sys.argv[1:]:
        data = json.loads(Path(path).read_bytes())
        for name, observation in read(data).items():
            print(data["runner"], name, json.dumps(observation, sort_keys=True))
