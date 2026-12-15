"""Separate the image response, cursor response and five observed screen states."""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from observe import children, require, stripe


def placement(screen, size):
    w, h = stripe(screen, size[0])
    require(screen["size"] == size and screen["following"] and screen["fallback"], "viewport or fallback")
    x, y = screen["stripe"][:2]
    expected = [x + 4*w, y + 2*h, x + 8*w, y + 4*h]
    pixels = screen["pixels"]
    require((screen["box"] is None) == (pixels == 0) and pixels >= 0, "missing pixel data")
    if not pixels:
        return "absent"
    if screen["box"] != expected or not .95 <= pixels / (8*w*h) <= 1:
        return "other"
    return "placed"


def compare(run, pane=None):
    if pane is not None:
        # E35a completed each independent host before selecting the wrong tmux client.
        require(run.get("failure") == "RuntimeError"
                and run["runs"]["tmux"]["child"].get("failure") == "CalledProcessError",
                "unexpected partial collection")
        for key in ("question", "method", "binary_sha256", "profile", "harness_sha256", "tmux", "system"):
            require(run[key] == pane[key], "mismatched hosts")
        correction, = children(pane, ("tmux",))
        run = {k: v for k, v in run.items() if k != "failure"}
        run["runs"] = {**run["runs"], correction[0]: pane["runs"]["tmux"]}
    results = {}
    for name, child in children(run, ("direct", "ssh", "tmux")):
        require(child["warmup"]["reply"] == "1b5b333b3752", "initial cursor")
        if name == "ssh":
            c = child["channel"]
            require(c["pty"] and c["closed"] and c["restored"] and c["slave"] == [80, 24], "server PTY")
        require([a["kind"] for a in child["arms"]] == ["inline", "shared", "missing"], "media controls")
        result = results[name] = {}
        for arm in child["arms"]:
            kind = arm["kind"]
            require(arm["exists"] == (kind == "shared") and arm["removed"], "file visibility or cleanup")
            if arm["exists"]:
                require(arm["source_digest"] == hashlib.sha256(bytes([255, 0, 240])*64).hexdigest(), "tile")
            require(arm["header"] == "a=T,f=24,s=8,v=8,i=73,c=4,r=2,t=" + ("d" if kind == "inline" else "f"),
                    "image request")
            raw = bytes.fromhex(arm["replies"])
            cursor = b"\x1b[8;1R"
            require(raw.count(cursor) == 1 and arm["elapsed_ns"] > 0, "cursor control")
            message = raw.replace(cursor, b"")
            match = re.fullmatch(rb"\x1b_Gi=73;([^\x1b]+)\x1b\\", message)
            require(not message or match, "ambiguous acknowledgement")
            require(arm["size"] == [90, 26] and arm["reset"] == [80, 24], "resize propagation")
            states = [placement(arm[stage], arm["size"] if stage in ("resized", "deleted") else arm["reset"])
                      for stage in ("before", "placed", "redraw", "resized", "deleted")]
            require(states[0] == "absent", "uncleared surface")
            result[kind] = dict(reply=match[1].decode() if match else None,
                                cursor_first=raw.startswith(cursor), states=states)
        require(result["inline"]["states"][1] == "placed", "no inline control")
    return results


if __name__ == "__main__":
    print(json.dumps(compare(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])), indent=2))
