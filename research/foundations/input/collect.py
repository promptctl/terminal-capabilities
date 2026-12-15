"""Observe Ink's first frame, a host-generated key and a successor reading the same PTY."""
import asyncio
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import termios
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import surface

QUERY = b"\x1b[?u"
FLAGS = rb"\x1b\[\?\d+u"
MODIFIED = rb"(?:\x01|\x1b\[97;5(?::\d+)?u)+"
ORDINARY = rb"(?:x|\x1b\[120(?::\d+)?(?:;\d+(?::\d+)?)?u)+"


def next_owner():
    current = termios.tcgetattr(0)[3]
    print(json.dumps(dict(echo=bool(current & termios.ECHO), canonical=bool(current & termios.ICANON))),
          flush=True)
    line = os.read(0, 256)
    if not re.fullmatch(rb"(?:\x1b\[\?\d+u)?NEXT\n", line):
        raise RuntimeError("unclassified successor input")
    print(line.hex(), flush=True)


def paint(root, probe):
    start = time.monotonic_ns()
    im = surface.screenshot(root)
    end = time.monotonic_ns()
    x, y, w, h = surface.locate(im)
    view = surface.control(root, "get-text", "--extent", "screen").splitlines()
    position = next(((i, line.index("Pick x")) for i, line in enumerate(view) if "Pick x" in line), None)
    r, col = position or (3, 0)
    light = []
    for i in range(col, col + (6 if position else 18)):
        cell = im.crop((x+w*i, y+h*r, x+w*(i+1), y+h*(r+1)))
        light.append(sum(n for n, rgb in cell.getcolors(w*h) if min(rgb) > 145))
    return dict(start=start - probe, end=end - probe, position=position, light=light,
                dimensions=im.size, stripe=[x, y, w, h], reference=im.getpixel((x+w, y+h//2)))


async def measure(root, app, mode, row, master, slave, transfer):
    start = time.monotonic_ns()
    events = row["events"] = []
    report = root / mode
    output = bytearray()

    def log(event, value=b""):
        events.append([time.monotonic_ns() - start, event, value.hex()])

    async def deliver(kind, data):
        received = await transfer("in", data)
        if os.write(master, received) != len(received):
            raise RuntimeError("short input")
        log(kind, received)

    async def route():
        data = os.read(master, 4096)
        if not data or len(output) + len(data) > 16384:
            raise RuntimeError("closed or excess output")
        output.extend(data)
        log("writer", data)
        surface.emit(await transfer("out", data))
        log("display", data)

    async def drain(seconds):
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0 and select.select([master], [], [], left)[0]:
            await route()

    def flags(event):
        sample = surface.ask(QUERY, rb"(?:" + FLAGS + rb")?", .35)
        answer = bytes.fromhex(sample["reply"])
        log(event, answer)
        if not answer:
            raise RuntimeError("no flags control at " + event)
        return answer

    termios.tcsetwinsize(slave, (24, 80))
    original = termios.tcgetattr(slave)
    row["entry_echo"] = bool(original[3] & termios.ECHO)
    surface.emit(b"\x1b[?25l\x1b[2J" + surface.CALIBRATION + b"\x1b[4;1H")
    entry = flags("entry")
    row["startup"] = []
    deadline = time.monotonic() + 4
    while True:
        try:
            row["blank"] = paint(root, start)
            if row["blank"]["position"] or any(row["blank"]["light"]):
                raise RuntimeError("contaminated baseline")
            break
        except ValueError as error:
            if not str(error).startswith("no reference stripe") or time.monotonic() > deadline:
                raise
            row["startup"].append(time.monotonic_ns() - start)
            time.sleep(.04)
    if mode in ("early", "stale"):
        await deliver("preload", entry)
        await drain(.03)
    env = dict(TERM="xterm-kitty", HOME=str(root), PATH="/opt/homebrew/bin:/usr/bin:/bin",
               LANG="en_US.UTF-8")
    log("spawn")
    child = subprocess.Popen(["node", app / "app.mjs", "auto", report], env=env, stdin=slave,
                             stdout=slave, stderr=subprocess.PIPE, start_new_session=True)
    try:
        answer = bytearray()
        deadline = time.monotonic() + 4
        while not (b"Pick x" in output and b"\x1b[?2026l" in output and re.fullmatch(FLAGS, answer)):
            if time.monotonic() > deadline or child.poll() is not None:
                raise RuntimeError("no frame or host response")
            ready = select.select([master, 0], [], [], .08)[0]
            if master in ready:
                await route()
            if 0 in ready:
                answer.extend(os.read(0, 128))
                if len(answer) > 32:
                    raise RuntimeError("unexpected input")
                if re.fullmatch(FLAGS, answer):
                    log("answer", answer)
                    row["reply_echo"] = bool(termios.tcgetattr(slave)[3] & termios.ECHO)
                    if mode in ("normal", "early"):
                        await deliver("release", bytes(answer))
        row["samples"] = []
        while time.monotonic() < deadline:
            sample = paint(root, start)
            row["samples"].append(sample)
            if sample["position"] and list(map(bool, sample["light"])) == [1, 1, 1, 1, 0, 1]:
                break
            await drain(.02)
        else:
            raise RuntimeError("picker not visible")
        await drain(.28)
        flags("active")
        for key, grammar in (("ctrl+a", MODIFIED), ("x", ORDINARY)):
            log("request-" + key)
            surface.control(root, "send-key", key)
            data = surface.incoming(.14, grammar)
            log("host-" + key, data)
            await deliver("send-" + key, data)
            await drain(.09)
        while child.poll() is None and time.monotonic() < deadline + 2:
            await drain(.04)
        row["exit"] = child.wait(timeout=.5)
        await drain(.04)
        error = child.stderr.read()
        if not re.fullmatch(rb"(?:\x1b\[\?25h)*", error):
            raise RuntimeError("unclassified stderr")
        row["stderr"] = error.hex()
        row["app"] = json.loads(report.read_bytes())
        row["returned_echo"] = bool(termios.tcgetattr(slave)[3] & termios.ECHO)
        log("exit")
        flags("after")
        # Use TCSANOW. A flush here would erase input intended for the next owner.
        termios.tcsetattr(slave, termios.TCSANOW, original)
        reader = subprocess.Popen([sys.executable, "-I", __file__, "--next"], stdin=slave,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        try:
            if not select.select([reader.stdout], [], [], 2)[0]:
                raise RuntimeError("no handoff")
            row["next"] = json.loads(reader.stdout.readline())
            log("ready")
            if mode in ("late", "stale"):
                await deliver("release", bytes(answer))
            await deliver("ordinary", b"NEXT\n")
            line, err = reader.communicate(timeout=2)
            if reader.returncode or err:
                raise RuntimeError("successor failed")
            log("read", bytes.fromhex(line.decode()))
            await drain(.08)
            visible = surface.control(root, "get-text", "--extent", "screen")
            row["next_visible"] = "NEXT" in visible
            row["echo_visible"] = "^[[?0uNEXT" in visible
        finally:
            if reader.poll() is None:
                reader.kill()
                reader.wait(timeout=2)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=2)
        termios.tcsetattr(slave, termios.TCSAFLUSH, original)
        row["reset"] = termios.tcgetattr(slave) == original


async def local(direction, data):
    return data


async def study(root, path, row, app, mode):
    row["warmup"] = surface.ask(b"\x1b[3;7H\x1b[6n", rb"(?:\x1b\[3;7R)?", 1)
    if not row["warmup"]["reply"]:
        raise RuntimeError("no cursor control")
    row.update(node=subprocess.check_output(["node", "--version"], text=True).strip(),
               lock=surface.digest(app / "package-lock.json"), fixture=surface.digest(app / "app.mjs"),
               channel_sha256=surface.digest(channel.__file__), mode=mode)
    master, slave = os.openpty()
    try:
        if path == "ssh":
            async with channel.route(row.setdefault("channel", {}), True, row["term"], row["size"]) as t:
                await measure(root, app, mode, row, master, slave, t)
        else:
            await measure(root, app, mode, row, master, slave, local)
    finally:
        os.close(master)
        os.close(slave)


def collect(root, path, row, app):
    def timed_out(signum, frame):
        row["waiting"] = []
        while frame:
            row["waiting"].append(frame.f_code.co_name)
            frame = frame.f_back
        raise RuntimeError("private operation timed out")

    signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(26)
    with surface.owner(row):
        route, mode = path.split("-")
        asyncio.run(study(root, route, row, Path(app), mode))
    signal.alarm(0)


if __name__ == "__main__":
    if sys.argv[1] == "--next":
        next_owner()
    else:
        import channel
        paths = [f"{path}-{mode}" for path in ("direct", "ssh")
                 for mode in ("normal", "early", "late", "stale")]
        surface.run("Q17.1", "M17.1e", collect, paths, timeout=35)
