"""Verify M10.6 media, controls and installed transfer outcomes."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from previews_read import read as widget_raster, require

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "evidence/E164.json"
WIDGET = ROOT / "evidence/E74.json"
CALLER = ROOT / "evidence/E164b.json"
RESULTS = {"inline": True, "file": True, "shared": True, "shared_missing": False,
           "ssh_visible": True, "ssh_guest_only": False, "wrapped": True}


def load(path):
    return json.loads(path.read_bytes())


def proof(path, expected):
    require(sha256(path.read_bytes()).hexdigest() == expected, "changed instrument or control")


def native(data):
    require(data["question"] == "Q10.1" and data["method"] == "M10.6" and not data.get("failure"), "native method")
    proof(ROOT / "implementation/image_transfer.py", data["recorder_sha256"])
    proof(ROOT / "foundations/surface.py", data["harness_sha256"])
    child = {}
    for name, run in data["runs"].items():
        row = run["child"]
        require(run["removed"] and run["host_exit"] == 0 and row["foreground"] and row["restored"], name + " cleanup")
        proof(ROOT / "implementation/kitty_scroll.py", row["raster_sha256"])
        child.update(row)
    direct = data["runs"]["direct"]["child"]
    require(any("OpenSSH_9.9p2" in row for row in direct["peer"]), "pinned SSH peer")
    result = {}
    for name, positive in RESULTS.items():
        row = child[name]
        attempt = row["scrolled"]
        reply = bytes.fromhex(attempt["reply"])
        require(attempt["attempts"] == 1 and attempt["wire_bytes"] >= attempt["frame_bytes"], name + " wire count")
        ref = name not in ("inline", "wrapped")
        candidate = bytes.fromhex(attempt["sent"])
        require((b"<reference>" in candidate) == ref, name + " sanitized wire")
        code = b"OK" if positive else b"EBADF:Failed to read image file"
        require(re.findall(rb"\x1b_G([^\\]+)\x1b\\", reply) == [b"i=84;" + code], name + " matching Kitty reply")
        for observer in ("kitty", "quartz"):
            paint, removed = attempt[observer], row["deleted"][observer]
            require(paint["marker"][0] > 200 and removed["marker"][2] > 200, name + " witness")
            x, y, w, h = paint["stripe"]
            expected = [x+4*w, y+2*h, x+8*w, y+4*h]
            require(paint["box"] == (expected if positive else None) and (paint["pixels"] > 5000 if positive else paint["pixels"] == 0),
                    name + " calibrated paint")
            require(removed["pixels"] == 0 and removed["box"] is None, name + " removal")
        result[name] = positive
    require(child["file"]["removed"], "file cleanup")
    require(child["shared"]["present_before"] and not child["shared"]["present_after_receiver"] and
            not child["shared"]["present_after"], "shared object consumption")
    for name, accessible in (("ssh_visible", True), ("ssh_guest_only", False)):
        row = child[name]
        require(row["receiver_file"] is accessible and row["sender_cleanup"] and row["receiver_cleanup"] and row["peer_exit"] == 0,
                name + " independent namespace")
        require(row["sender_sha256"] == sha256(bytes([255,0,240])*64).hexdigest(), name + " sender tile")
    original = bytes.fromhex(child["inline"]["scrolled"]["sent"]).split(b"\x1b_G", 1)[1].split(b"\x1b\\", 1)[0]
    original = b"\x1b_G" + original + b"\x1b\\"
    wrapped = b"\x1bPtmux;" + original.replace(b"\x1b", b"\x1b\x1b") + b"\x1b\\"
    require(wrapped in bytes.fromhex(child["wrapped"]["scrolled"]["sent"]), "independently serialized DCS")
    require(len(wrapped) == child["wrapped"]["scrolled"]["wire_bytes"], "actual DCS length")
    return result


def widget(data):
    boxes = widget_raster(data)
    cell = boxes["cell"]["boxes"][0]
    require(cell and boxes["joined"]["boxes"][0] == cell, "matched assembled and single raster")
    require(not any(boxes[name]["boxes"][0] for name in ("oversize", "native-parts", "download")), "widget refusal controls")
    return {"cell": bool(cell), "native": bool(boxes["native-parts"]["boxes"][0])}


def read(data):
    require(data["method"] == "M10.6b" and data["package"] == "0.54.0" and not data["exit"] and not data["diagnostics"],
            "archive trial")
    for path, expected in data["controls"].items():
        proof(ROOT / path, expected)
    proof(ROOT / "implementation/image_transfer_trial.mjs", data["caller"])
    proof(ROOT / "implementation/image_transfer_trial.py", data["recorder"])
    proof(ROOT / "implementation/session_trial.py", data["tools"]["session_trial.py"])
    observed = native(load(NATIVE))
    widget(load(WIDGET))
    direct, tmux = (load(NATIVE)["runs"][route]["child"] for route in ("direct", "tmux"))
    cases = {row["name"]: row for row in data["cases"]}
    success = {"inline": ("image.kitty.inline",0,[direct["inline"]["scrolled"]["wire_bytes"]]),
               "file": ("image.kitty.file",0,[direct["file"]["scrolled"]["wire_bytes"]]),
               "shared": ("image.kitty.shared",0,[direct["shared"]["scrolled"]["wire_bytes"]]),
               "ssh-visible": ("image.kitty.file",0,[direct["ssh_visible"]["scrolled"]["wire_bytes"]]),
               "ssh-fallback": ("image.kitty.inline",1,[direct["inline"]["scrolled"]["wire_bytes"]]),
               "wrapped-exact": ("image.kitty.inline",0,[tmux["wrapped"]["scrolled"]["wire_bytes"]]),
               "iterm-decoder": ("image.iterm.single",0,[266]),
               "iterm-relay": ("image.iterm.multipart",1,[78,81,81,81,21,15])}
    refused = {"missing-shared":"image.unresolved-medium", "ssh-guest-only":"image.unresolved-medium",
               "grant-refused":"image.reference-grant-required", "wrapped-overflow":"size-limit",
               "iterm-native-parts":"image.native-multipart-unverified",
               "iterm-assembly-overflow":"image.assembled-frame-too-large","shorter-frame-overflow":"size-limit"}
    require(set(cases) == set(success) | set(refused) and len(cases) == len(data["cases"]), "matrix")
    for name, (operation,index,writes) in success.items():
        row = cases[name]
        require(row["action"] == {"kind":"preview","operation":operation,"index":index} and row["writes"] == writes,name)
    for name, cause in refused.items():
        require(cases[name]["action"] == {"kind":"text","cause":cause} and cases[name]["writes"] == [],name)
    shorter = cases["shorter-frame-overflow"]["choices"][0]["limit"]
    require([f["transmitted"] for f in shorter] == [105,107] and "failure" not in shorter[0] and
            shorter[1]["at"] == 0 and shorter[1]["failure"] == "size-limit", "per-frame boundary")
    return len(cases), sum(observed.values())


if __name__ == "__main__":
    for path in [CALLER, CALLER.with_name("E164c.json")]:
        cases, paints = read(load(path))
        print(f"{path.stem}: {cases} installed comparisons and {paints} calibrated native paints")
