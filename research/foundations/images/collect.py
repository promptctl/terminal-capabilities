"""One 8×8 RGB tile, placed at column 5 row 3 across four columns and two rows."""
import asyncio
import base64
import os
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel
import surface

RGB = bytes([255, 0, 240]) * 64
START = b"\x1b_G"
END = b"\x1b\\"
DELETE = START + b"a=d,d=I,i=73" + END
GRAMMAR = rb"(?:\x1b_Gi=73(?:,p=\d+)?;[^\x1b]{1,256}\x1b\\|\x1b\[\d+;\d+R)*"


def observe(root):
    from PIL import ImageChops
    time.sleep(.24)
    im = surface.screenshot(root)
    x, y, w, h = stripe = surface.locate(im)
    r, g, b = im.split()
    magenta = ImageChops.subtract(ImageChops.darker(r, b), g).point(lambda p: 255 if p > 100 else 0)
    text = surface.control(root, "get-text", "--extent", "screen")
    return dict(dimensions=im.size, stripe=stripe, reference=im.getpixel((x + w, y + h//2)),
                size=list(os.get_terminal_size(1)), box=magenta.getbbox(), pixels=magenta.histogram()[255],
                following="AFTER" in text, fallback="[tile]" in text)


def wrap(path, data):
    if path == "tmux":
        return b"\x1bPtmux;" + data.replace(b"\x1b", b"\x1b\x1b") + END
    return data


async def collect_arms(root, path, row, exchange):
    async def send(data):
        surface.emit(await exchange("out", data))

    async def size(target):
        surface.control(root, "resize-os-window", "--width", str(target[0]), "--height", str(target[1]))
        limit = time.monotonic() + 2
        while list(os.get_terminal_size(1)) != target and time.monotonic() < limit:
            time.sleep(.03)
        actual = list(os.get_terminal_size(1))
        return await exchange("resize", actual)

    row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", GRAMMAR, .8)
    file = root / "tile.rgb"
    row["arms"] = []
    for kind in ("inline", "shared", "missing"):
        arm = dict(kind=kind)
        row["arms"].append(arm)
        if kind == "shared":
            file.write_bytes(RGB)
        arm["exists"] = file.exists()
        arm["source_digest"] = surface.digest(file) if file.exists() else None
        payload = RGB if kind == "inline" else os.fsencode(file)
        header = b"a=T,f=24,s=8,v=8,i=73,c=4,r=2,t=" + (b"d" if kind == "inline" else b"f")
        arm["header"] = header.decode()
        arm["bytes"] = len(payload)
        await send(b"\x1b[2J" + surface.CALIBRATION + b"\x1b[7;1H[tile] AFTER\x1b[3;5H")
        arm["before"] = observe(root)
        start = time.monotonic_ns()
        await send(wrap(path, START + header + b";" + base64.b64encode(payload) + END))
        await send(b"\x1b[8;1H\x1b[6n")
        answer = await exchange("in", surface.incoming(.45, GRAMMAR))
        arm["elapsed_ns"] = time.monotonic_ns() - start
        arm["replies"] = answer.replace(os.fsencode(root), b"<private>").hex()
        arm["placed"] = observe(root)
        if path == "tmux":
            client, = subprocess.check_output(["tmux", "-S", root / "tmux", "list-clients", "-F",
                                               "#{client_name}"], text=True, timeout=3).splitlines()
            subprocess.run(["tmux", "-S", root / "tmux", "refresh-client", "-t", client],
                           check=True, timeout=3)
        else:
            surface.control(root, "action", "clear_terminal", "scrollback", "active")
        arm["redraw"] = observe(root)
        arm["size"] = await size([90, 26])
        arm["resized"] = observe(root)
        await send(wrap(path, DELETE))
        arm["deleted"] = observe(root)
        if file.exists():
            file.unlink()
        arm["removed"] = not file.exists()
        arm["reset"] = await size([80, 24])


async def passthrough(direction, data):
    return data


async def trial(root, path, row):
    if path == "ssh":
        row["channel_sha256"] = surface.digest(channel.__file__)
        async with channel.route(row.setdefault("channel", {}), True, row["term"], row["size"]) as transfer:
            await collect_arms(root, path, row, transfer)
    else:
        await collect_arms(root, path, row, passthrough)


def collect(root, path, row, *options):
    with surface.owner(row):
        asyncio.run(trial(root, path, row))


if __name__ == "__main__":
    routes = ("tmux",) if "--pane-only" in sys.argv else ("direct", "ssh", "tmux")
    surface.run("Q10.1", "M10.1", collect, routes, timeout=35)
