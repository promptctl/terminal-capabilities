"""Independently score the live viewer's planned/committed bounds and cleanup."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from previews_read import bounds, require

ROOT = Path(__file__).resolve().parents[1]


def proof(file, expected):
    require(sha256(file.read_bytes()).hexdigest() == expected, "instrument or control changed")


def raster(sample, who, target=None, red=False):
    require(any("[viewer-" + who + "]" in text for _,text in sample["lines"]), "visible label " + who)
    for observer in ("kitty","quartz"):
        result = sample[observer]
        x,y,cell,line = result["stripe"]
        witness = result["marker"][0 if red else 2]
        require(witness > 200 and sample["observed_ns"] >= result["elapsed_ns"] > 0, observer + " raster witness")
        if target is None:
            require(result["box"] is None and result["pixels"] == 0, observer + " blank")
        else:
            row,col,rows,cols = target
            expected = [x+(col-1)*cell,y+(row-1)*line,x+(col-1+cols)*cell,y+(row-1+rows)*line]
            require(result["box"] == expected and result["pixels"] > 5000, observer + " tile bounds")


def painted(run, who, name, row, col, kind):
    step = run[name]
    require(step["plan"]["current"] and step["plan"]["recipient"] == who and step["commit"]["recipient"] == who and
            step["receipt"]["accepted"], "paint receipt " + name)
    plan = step["plan"]["action"]
    require(plan == {"kind":kind,"index":0,"bounds":{"row":row,"column":col,"rows":2,"columns":4}},
            "plan " + name)
    command = bytes.fromhex(step["commit"]["wire"])
    require(command.startswith(f"\x1b[{row};{col}H\x1b_Ga=T,C=1".encode()) and
            re.search(rb",i=(85|86),s=8,v=8,c=4,r=2;",command) and command.endswith(b"\x1b\\"),
            "placement command " + name)
    ident = b"85" if who == "A" else b"86"
    sample = step["scrolled"]
    require(command in bytes.fromhex(sample["sent"]) and b"\x1b_Gi="+ident+b";OK\x1b\\" in bytes.fromhex(sample["reply"]),
            "placement wrote to receiver " + name)
    raster(sample,who,(row,col,2,4),red=True)


def cleanup(run,who):
    step = run["clean_" + who]
    ident = b"85" if who == "A" else b"86"
    command = b"\x1b_Ga=d,d=I,i=" + ident + b"\x1b\\"
    require(step["plan"] == dict(action="remove",current=True,recipient=who) and
            step["commit"] == dict(wire=command.hex(),recipient=who) and step["receipt"]["accepted"],
            "owned removal receipt " + who)
    require(command in bytes.fromhex(step["deleted"]["sent"]), "committed removal " + who)
    raster(step["deleted"],who)


def read(data):
    require(data["question"] == "Q10.1" and data["method"] == "M10.7" and data["package"] == "0.55.0", "installed archive")
    for path,expected in data["instruments"].items():
        proof(ROOT / "implementation" / path,expected)
    for name,expected in data["evidence"].items():
        proof(ROOT / "evidence" / (name+".json"),expected)
    native = data["native"]
    require(native["exit"] == 0 and native["closed"] == {"closed":True} and native["build"].startswith("kitty 0.51.1 "),
            "native isolation")
    e164 = json.loads((ROOT / "evidence/E164.json").read_bytes())
    require(native["binary_sha256"] == e164["binary_sha256"], "native build drift")
    a,b = (native["runs"][who]["child"] for who in ("A","B"))
    for who in "AB":
        run = native["runs"][who]
        require(run["removed"] and run["host_exit"] == 0 and run["child"]["restored"] and run["child"]["foreground"],
                "private receiver cleanup " + who)
    require(a["attach"]["grid"] == [80,24] and a["resize_notice"] == {"previous":False,"grid":[64,20]} and
            b["attach"] == {"recipient":"B","grid":[64,20]}, "live geometry")
    painted(a,"A","initial",20,76,"place")
    require(a["scroll_notice"] == {"previous":False} and any(line == 6 and text == "[viewer-A]" for line,text in a["scrolled"]["lines"]),
            "ordinary text moved up exactly one row")
    require(bytes.fromhex(a["scrolled"]["sent"]).startswith(b"\x1b[S") and b"\x1b_G" not in bytes.fromhex(a["scrolled"]["sent"]),
            "scroll without another transfer")
    raster(a["scrolled"],"A",(19,76,2,4),red=True)
    painted(a,"A","after_scroll",19,76,"repaint")
    raster(a["before_resize_paint"],"A")
    painted(a,"A","after_resize",19,61,"repaint")
    cleanup(a,"A")
    painted(a,"A","last_A",19,61,"place")
    require(a["deferred"] == {"place":True,"kind":"repaint","remove":True} and
            b["old"] == {"wire":"","place":False,"remove":False,"received":False,"released":False,"recipient":"B"}, "old work refused")
    raster(b["before_B"],"B")
    painted(b,"B","paint_B",19,61,"place")
    cleanup(b,"B")

    widget = data["widget"]
    e74 = json.loads((ROOT / "evidence/E74.json").read_bytes())
    require(widget["engine"] == e74["engine"] and widget["addon_sha256"] == e74["addon_sha256"] and
            widget["machine"] == {"kind":"skip"} and widget["disconnected"] and not widget["errors"],"widget setup")
    good,bad = widget["results"]
    good_box = bounds(good)
    require(good["enabled"] and good["action"]["kind"] == "place" and good_box and all(good_box[4:]) and good["cleared"],
            "widget placement and owner cleanup")
    require(not bad["enabled"] and bad["action"] == {"kind":"text"} and not bounds(bad) and
            any("[preview unavailable]" in line for line in bad["text"]) and b"1337" not in bytes.fromhex(bad["wire"]),
            "widget text fallback")
    require(all(row["downloads"] == 0 and bounds(row["after"]) is None and row["disposed"] and
                row["cleanup"] == "[viewer closed]" for row in (good,bad)), "widget erased or blank")
    return "Kitty scroll, resize, equal-size replacement and cleanup; separate widget paint, erasure and fallback"


if __name__ == "__main__":
    targets = sys.argv[1:] or [str(ROOT/"evidence/E165d.json")]
    for item in targets:
        print(read(json.loads(Path(item).read_bytes())))
