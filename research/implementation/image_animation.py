"""M10.8. Independently observe Kitty frame changes, composition and virtual cells."""
import base64
from pathlib import Path
import sys
import time
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kitty_scroll import surface

MAGENTA, CYAN = (255,0,240), (0,255,255)
YELLOW, GREEN = (255,235,0), (0,235,0)
GREEN_STRIPE = surface.CALIBRATION
ESC, END = b"\x1b_G", b"\x1b\\"
MARK = b"\x1b7\x1b[15;1H\x1b[48;2;255;0;0m \x1b[0m\x1b8"


def apc(keys, rgb=b""):
    return ESC + keys.encode() + (b";" + base64.b64encode(rgb) if rgb else b"") + END


def tile(id, colour=MAGENTA):
    return b"\x1b[4;5H" + apc(f"a=T,C=1,t=d,f=24,i={id},s=8,v=8,c=4,r=2",bytes(colour)*64)


def reset(label):
    return b"\x1b[2J" + GREEN_STRIPE + b"\x1b[8;1H[" + label.encode() + b"]"


def crop(image, start, anchor=None):
    x,y,w,h = surface.locate(image if anchor is None else image.crop((0,0,image.width,anchor[1]+anchor[3])))
    # Surrounding blank pixels keep the region independent of the intended colour pattern.
    left, top, width, height = x+2*w,y+h,8*w,6*h
    region = image.crop((left,top,left+width,top+height)).convert("RGB")
    data = base64.b64encode(zlib.compress(region.tobytes(),9)).decode()
    return dict(stripe=[x,y,w,h], width=width, height=height, rgb=data,
                marker=image.getpixel((x+w//2,y+14*h+h//2)),ns=time.monotonic_ns()-start)


def snapshot(root, start, anchors=None):
    from PIL import Image
    raster = root / "animation.png"
    surface.control(root,"screenshot",str(raster))
    with Image.open(raster) as image:
        rendered = crop(image.convert("RGB"),start,anchors and anchors["kitty"]["stripe"])
    raster.unlink()
    visible = crop(surface.screenshot(root),start,anchors and anchors["quartz"]["stripe"])
    text = surface.control(root,"get-text","--extent","screen")
    return dict(kitty=rendered,quartz=visible,lines=[[i,line.rstrip()] for i,line in
        enumerate(text.splitlines(),1) if line.strip()])


def observe(root, route, row, *unused):
    with surface.owner(row):
        surface.emit(reset("animation")+MARK)
        stop = time.monotonic() + 4
        while True:
            try:
                row["ready"] = snapshot(root,time.monotonic_ns())
                break
            except ValueError:
                if time.monotonic() > stop:
                    raise
                time.sleep(.04)

        def sample(series, name, wire=b""):
            start = time.monotonic_ns()
            result = surface.ask(wire+MARK+b"\x1b[6n",rb"[\s\S]{0,8192}",.18)
            series[name] = {**result,**snapshot(root,start,row["ready"])}

        def running(series, name, wire):
            start = time.monotonic_ns()
            commitment = surface.ask(wire+MARK,rb"[\s\S]{0,8192}",.05)
            captures = []
            while time.monotonic_ns()-start < 2_650_000_000:
                captures.append(crop(surface.screenshot(root),start,row["ready"]["quartz"]["stripe"]))
                time.sleep(.095)
            series[name] = {**commitment,"quartz":captures}

        features = row["loop"] = {}
        sample(features,"base",tile(85))
        sample(features,"added",apc("a=f,i=85,f=24,t=d,s=8,v=8,z=550",bytes(CYAN)*64))
        sample(features,"pinned_second",apc("a=a,i=85,c=2"))
        running(features,"running",apc("a=a,i=85,r=1,z=550")+apc("a=a,i=85,c=1,s=3"))
        running(features,"scrolled_loop",b"\x1b[S"+GREEN_STRIPE)
        sample(features,"composition_before",apc("a=a,i=85,s=1,c=2"))
        sample(features,"composition_invalid",apc("a=c,i=85,r=1,c=2,w=9,h=8,C=1"))
        sample(features,"composed",apc("a=c,i=85,r=1,c=2,w=4,h=8,X=0,Y=0,x=0,y=0,C=1"))
        sample(features,"source_unchanged",apc("a=a,i=85,c=1"))
        sample(features,"deleted",apc("a=d,d=I,i=85"))

        static = row["lost"] = {}
        sample(static,"base",reset("static")+tile(85))
        sample(static,"cannot_advance",apc("a=a,i=85,c=2"))
        sample(static,"deleted",apc("a=d,d=I,i=85"))

        cells = row["placeholder"] = {}
        _,_,width,height = row["ready"]["kitty"]["stripe"]
        palette = [[MAGENTA,CYAN],[YELLOW,GREEN]]
        pixels = bytes(component for y in range(height) for x in range(width)
            for component in palette[int(y>=height//2)][int(x>=width//2)])
        sample(cells,"virtual_only",reset("anchor")+apc(f"a=T,U=1,C=1,t=d,f=24,i=86,s={width},v={height},c=2,r=2",pixels))

        def glyphs(ident):
            marks = ["\u0305","\u030d"]
            return b"".join(f"\x1b[{4+r};5H\x1b[38;5;{ident}m".encode() +
                "".join("\U0010eeee"+marks[r]+m for m in marks).encode() + b"\x1b[0m" for r in range(2))

        sample(cells,"wrong_id",glyphs(87))
        sample(cells,"anchored",glyphs(86))
        sample(cells,"scrolled",b"\x1b[S"+GREEN_STRIPE)
        sample(cells,"erased",b"\x1b[3;5H  \x1b[4;5H  ")
        sample(cells,"released",apc("a=d,d=I,i=86"))
        sample(cells,"no_virtual_image",glyphs(86))


if __name__ == "__main__":
    surface.run("Q10.1","M10.8",observe,routes=("direct",),timeout=28)
