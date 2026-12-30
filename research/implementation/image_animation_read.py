"""Score the independently captured RGBs for the Kitty effects in M10.8."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "evidence/E166.json"
REPLY = re.compile(rb"\x1b_G([^;]*);([^\x1b]+)\x1b\\")
CPR = re.compile(rb"\x1b\[\d+;\d+R")
MARK = b"\x1b7\x1b[15;1H"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_bytes())


def verify(path,wanted):
    require(sha256(path.read_bytes()).hexdigest() == wanted, "changed instrument " + path.name)


def tone(r,g,b):
    if r > 150 and b > 130 and g < 115:
        return "m"
    if r < 135 and g > 140 and b > 145:
        return "c"
    if r > 155 and g > 145 and b < 130:
        return "y"
    if r < 140 and g > 145 and b < 125:
        return "g"
    return "."


def reading(snapshot,row,col,rows,cols):
    _,_,cw,ch = snapshot["stripe"]
    w,h = snapshot["width"],snapshot["height"]
    require(w == 8*cw and h == 6*ch and snapshot["marker"][0] > 200 and snapshot["ns"] > 0, "calibrated witness")
    raw = zlib.decompress(b64decode(snapshot["rgb"],validate=True))
    require(len(raw) == 3*w*h, "calibrated crop dimensions")
    raster = [tone(*raw[i:i+3]) for i in range(0,len(raw),3)]
    left,top = (col-3)*cw,(row-2)*ch
    right,bottom = left+cols*cw,top+rows*ch
    quads = "".join(raster[int(y)*w+int(x)] for y in (top+(bottom-top)/4,top+3*(bottom-top)/4)
        for x in (left+(right-left)/4,left+3*(right-left)/4))
    marked = [divmod(i,w) for i,t in enumerate(raster) if t != "."]
    if not marked:
        return (quads,None)
    ys,xs = zip(*marked)
    return quads,tuple(actual-expected for actual,expected in
        zip((min(xs),min(ys),max(xs)+1,max(ys)+1),(left,top,right,bottom)))


def raster(sample,expected,row=4,cols=4,label=None):
    if label:
        require(any("["+label+"]" in text for _,text in sample["lines"]), "ordinary text survived")
    for observer in ("kitty","quartz"):
        quads, offset = reading(sample[observer],row,5,2,cols)
        require(quads == expected and
                (offset is None if expected == "...." else offset is not None and all(abs(n)<=1 for n in offset)),
                observer + " expected " + expected + ", observed " + str((quads,offset)))


def reply(sample,id):
    raw = bytes.fromhex(sample["reply"])
    require(not CPR.sub(b"",REPLY.sub(b"",raw)), "unrelated reply bytes")
    matches = REPLY.findall(raw)
    require(all(b"i="+str(id).encode() in keys.split(b",") for keys,_ in matches), "reply image ID")
    return [code.decode("ascii") for _,code in matches]


def command(sample):
    wire,mark,witness = bytes.fromhex(sample["sent"]).partition(MARK)
    require(mark and b"255;0;0m" in witness, "command witness")
    return wire


def apc(keys,tile=b""):
    return b"\x1b_G" + keys + (b";"+b64encode(tile) if tile else b"") + b"\x1b\\"


def glyphs(ident):
    marks = "\u0305\u030d"
    return b"".join(f"\x1b[{4+row};5H\x1b[38;5;{ident}m".encode() +
        "".join("\U0010eeee"+marks[row]+col for col in marks).encode()+b"\x1b[0m" for row in range(2))


def playback(sample,row):
    observed = []
    previous = 0
    for timepoint in sample["quartz"]:
        require(timepoint["ns"] > previous, "nonmonotonic playback")
        previous = timepoint["ns"]
        code,offset = reading(timepoint,row,5,2,4)
        require(code in ("mmmm","cccc") and offset is not None and all(abs(n)<=1 for n in offset),
                "playback crop and viewport")
        if not observed or code != observed[-1]:
            observed.append(code)
    require(len(observed) >= 3 and (row == 3 or observed[0] == "mmmm"), "no terminal-paced progression")
    return observed


def native(control):
    require(control["question"] == "Q10.1" and control["method"] == "M10.8" and
        control["build"].startswith("kitty 0.51.1 ") and not control.get("failure"), "native method")
    verify(ROOT/"implementation/image_animation.py",control["recorder_sha256"])
    verify(ROOT/"foundations/surface.py",control["harness_sha256"])
    prior = load(ROOT/"evidence/E164.json")
    require(control["binary_sha256"] == prior["binary_sha256"], "Kitty build changed")
    run = control["runs"]["direct"]
    child = run["child"]
    require(run["host_exit"] == 0 and run["removed"] and child["restored"] and child["foreground"] and
        child["size"] == [80,24], "private owner cleanup")
    loop = child["loop"]
    base = b"\x1b[4;5H"+apc(b"a=T,C=1,t=d,f=24,i=85,s=8,v=8,c=4,r=2",bytes([255,0,240])*64)
    require(command(loop["base"]) == base and command(loop["added"]) ==
            apc(b"a=f,i=85,f=24,t=d,s=8,v=8,z=550",bytes([0,255,255])*64) and
            command(loop["pinned_second"]) == apc(b"a=a,i=85,c=2"), "distinct frames and explicit selection")
    raster(loop["base"],"mmmm",label="animation")
    require(reply(loop["base"],85) == ["OK"] and reply(loop["added"],85) == ["OK"], "upload reply")
    raster(loop["pinned_second"],"cccc",label="animation")
    require(command(loop["running"]) == apc(b"a=a,i=85,r=1,z=550")+apc(b"a=a,i=85,c=1,s=3") and
        command(loop["scrolled_loop"]) == b"\x1b[S\x1b[H\x1b[48;2;0;240;32m          \x1b[0m", "one start and scroll")
    phases = [playback(loop["running"],4),playback(loop["scrolled_loop"],3)]
    require([8,"[animation]"] in loop["base"]["lines"] and [7,"[animation]"] in loop["composition_before"]["lines"],
            "ordinary label moved with animated tile")
    require(command(loop["composition_before"]) == apc(b"a=a,i=85,s=1,c=2") and
            command(loop["composition_invalid"]) == apc(b"a=c,i=85,r=1,c=2,w=9,h=8,C=1") and
            command(loop["composed"]) == apc(b"a=c,i=85,r=1,c=2,w=4,h=8,X=0,Y=0,x=0,y=0,C=1") and
            command(loop["source_unchanged"]) == apc(b"a=a,i=85,c=1"), "registered composition stimulus")
    raster(loop["composition_before"],"cccc",row=3,label="animation")
    raster(loop["composition_invalid"],"cccc",row=3,label="animation")
    require(any(code.startswith("EINVAL") for code in reply(loop["composition_invalid"],85)), "controlled composition refusal")
    raster(loop["composed"],"mcmc",row=3,label="animation")
    raster(loop["source_unchanged"],"mmmm",row=3,label="animation")
    raster(loop["deleted"],"....",row=3,label="animation")
    require(command(loop["deleted"]) == apc(b"a=d,d=I,i=85"), "original image targeted")
    lost = child["lost"]
    raster(lost["base"],"mmmm",label="static")
    raster(lost["cannot_advance"],"mmmm",label="static")
    require(command(lost["base"]).endswith(base) and command(lost["cannot_advance"]) == apc(b"a=a,i=85,c=2") and
            command(lost["deleted"]) == apc(b"a=d,d=I,i=85"), "selected withheld frame")
    raster(lost["deleted"],"....",label="static")
    anchor = child["placeholder"]
    virtual = command(anchor["virtual_only"])
    _,_,w,h = child["ready"]["kitty"]["stripe"]
    expected_ink = ((bytes([255,0,240]),bytes([0,255,255])),(bytes([255,235,0]),bytes([0,235,0])))
    texels = b"".join(expected_ink[int(y>=h//2)][int(x>=w//2)] for y in range(h) for x in range(w))
    require(virtual.endswith(apc(f"a=T,U=1,C=1,t=d,f=24,i=86,s={w},v={h},c=2,r=2".encode(),texels)) and
            command(anchor["wrong_id"]) == glyphs(87) and command(anchor["anchored"]) == glyphs(86) and
            command(anchor["no_virtual_image"]) == glyphs(86), "virtual tile and exact glyph identity")
    require(command(anchor["scrolled"]).startswith(b"\x1b[S") and b"\x1b_G" not in command(anchor["scrolled"]) and
            command(anchor["erased"]) == b"\x1b[3;5H  \x1b[4;5H  " and
            command(anchor["released"]) == apc(b"a=d,d=I,i=86"), "moves text and releases virtual storage")
    for name in ("virtual_only","wrong_id"):
        raster(anchor[name],"....",cols=2,label="anchor")
    raster(anchor["anchored"],"mcyg",cols=2,label="anchor")
    raster(anchor["scrolled"],"mcyg",row=3,cols=2,label="anchor")
    require(any(line == 3 and "\U0010eeee" in text for line,text in anchor["scrolled"]["lines"]) and
        any(line == 7 and "[anchor]" in text for line,text in anchor["scrolled"]["lines"]), "cells and text scrolled")
    for name in ("erased","released","no_virtual_image"):
        raster(anchor[name],"....",row=3,cols=2,label="anchor")
    return {"progression":phases,"animation":True,"frames":True,"composition":True,"placeholders":True}


if __name__ == "__main__":
    data = load(Path(sys.argv[1]) if len(sys.argv)>1 else CONTROL)
    print(json.dumps(native(data)))
