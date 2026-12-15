"""M13.6 controller and launch barrier. Only inside a fresh disposable Mac."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
import time

ROOT = Path("/tmp/tc-warp")
TMUX = str(ROOT / "tmux")
PILOT = ROOT / "pilot"
BUNDLE = "dev.warp.Warp-Stable"


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def owned(pid):
    while pid > 1:
        if pid == int((PILOT / "pid").read_text()):
            return True
        pid = int(command("ps", "-p", str(pid), "-o", "ppid="))
    return False


def launch(case, child):
    # [LAW:no-ambient-temporal-coupling] Never probe the PTY until the controller
    # sees this exact launch in the foreground of the intended Warp window.
    marker = dict(warp_ancestor=owned(os.getpid()), foreground=os.tcgetpgrp(0) == os.getpgrp(),
                  paired_pty=os.ttyname(0) == os.ttyname(1))
    (case / "marker").write_text(json.dumps(marker))
    child["wait"](case / "release", 10)
    transitions = []
    try:
        if case.name == "alternate":
            child["output"](b"\x1b[?1049h")
            transitions.append("1b5b3f3130343968")
        child["child"]("direct", case, TMUX)
    finally:
        if case.name == "alternate":
            child["output"](b"\x1b[?1049l")
            transitions.append("1b5b3f313034396c")
        (case / "done").write_text(json.dumps(transitions))


def window():
    import Quartz as q
    from AppKit import NSWorkspace

    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    pid = int((PILOT / "pid").read_text())
    if app.bundleIdentifier() != BUNDLE or app.processIdentifier() != pid:
        raise RuntimeError("Warp lost focus")
    number, = [w["kCGWindowNumber"] for w in q.CGWindowListCopyWindowInfo(q.kCGWindowListOptionOnScreenOnly, 0)
               if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0]
    return number


def start(number):
    import Quartz as q

    # US input source. Emit a single command to the visible disposable zsh.
    codes = dict(zip("/tmpc-warun\n", [44, 17, 46, 35, 8, 27, 13, 0, 15, 32, 45, 36], strict=True))
    for char in "/tmp/tc-warp/run\n":
        if window() != number:
            raise RuntimeError("window changed")
        for down in (True, False):
            event = q.CGEventCreateKeyboardEvent(None, codes[char], down)
            q.CGEventSetFlags(event, 0)
            q.CGEventPost(q.kCGHIDEventTap, event)
        time.sleep(.04)


def capture(number):
    from PIL import Image

    if number != window():
        raise RuntimeError("window changed")
    path = ROOT / "screen.png"
    try:
        subprocess.run(["screencapture", "-x", "-o", "-l", str(number), path], check=True)
        return Image.open(path).convert("RGB")
    finally:
        path.unlink(missing_ok=True)


def bars(image):
    from PIL import ImageChops

    r, g, b = image.split()
    mask = ImageChops.darker(r.point(lambda v: 255 if v < 100 else 0),
                             g.point(lambda v: 255 if v > 190 else 0))
    mask = ImageChops.darker(mask, b.point(lambda v: 255 if v < 120 else 0))
    mask.paste(0, (0, 0, 160, 64))  # Exclude the green full-screen button.
    return mask.getbbox(), mask.histogram()[255]


def observe(before, after):
    # [LAW:effects-at-boundaries] Keep only window geometry and derived counts.
    previous, low = bars(before)
    rect, high = bars(after)
    return dict(before=before.size, after=after.size, before_bounds=previous,
                after_bounds=rect, before_green=low, after_green=high)


def run(case, child):
    case.mkdir()
    number = window()
    runner = ROOT / "run"
    runner.write_text(f"#!/bin/sh\nexec {sys.executable} -IB {ROOT}/guest.py {case.name} launch\n")
    runner.chmod(0o700)
    result = dict(utc=datetime.now(timezone.utc).isoformat(), screen=case.name)
    start(number)
    child["wait"](case / "marker", 10)
    marker = json.loads((case / "marker").read_bytes())
    if not all(marker.values()):
        raise RuntimeError("wrong child")
    result["launch"] = marker
    before = capture(number)
    (case / "release").touch()
    for route in ("direct", "tmux"):
        ready = case / (route + ".ready")
        until = time.monotonic() + 12
        while not ready.exists() and not (case / "done").exists() and time.monotonic() < until:
            time.sleep(.02)
        if not ready.exists():
            break
        time.sleep(.25)
        after = capture(number)
        result[route + "_surface"] = observe(before, after)
        (case / (route + ".observed")).touch()
        if route == "direct":
            time.sleep(.6)  # The pane is asking its six 160 ms questions.
            before = capture(number)
    child["wait"](case / "done", 18)
    result["requests"] = json.loads((case / "done").read_bytes())
    for route in ("direct", "tmux"):
        path = case / (route + ".json")
        if path.exists():
            result[route] = json.loads(path.read_bytes())
    result["warp_frontmost"] = window() == number
    check = subprocess.run([TMUX, "-S", case / "sock", "list-sessions"],
                           text=True, capture_output=True, timeout=3)
    result["no_server"] = check.returncode == 1 and (
        "no server running" in check.stderr or "No such file" in check.stderr)
    return result


def identity(child):
    bundle = ROOT / "Warp.app"
    subprocess.run(["codesign", "--verify", "--deep", "--strict", bundle], check=True)
    signed = subprocess.run(["codesign", "-dvvv", bundle], text=True, check=True,
                            capture_output=True).stderr.splitlines()
    keys = ["Identifier", "TeamIdentifier", "CDHash"]
    app = {k: next(s.split("=", 1)[1] for s in signed if s.startswith(k + "=")) for k in keys}
    app["version"] = command("plutil", "-extract", "CFBundleShortVersionString", "raw",
                             bundle / "Contents/Info.plist")
    app["sha256"] = sha256((bundle / "Contents/MacOS/stable").read_bytes()).hexdigest()
    return dict(question="Q13.1", method="M13.6", system=platform.mac_ver()[0],
                build=command("sw_vers", "-buildVersion"), arch=platform.machine(),
                python=platform.python_version(), zsh=command("zsh", "--version"),
                tmux=command(TMUX, "-V"), warp=app, stimulus=child["PATCH"].hex(),
                recorder_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                child_sha256=sha256((ROOT / "child.py").read_bytes()).hexdigest())


if __name__ == "__main__":
    probe = runpy.run_path(str(ROOT / "child.py"))
    directory = ROOT / sys.argv[1]
    if sys.argv[2:] == ["launch"]:
        launch(directory, probe)
    else:
        record = identity(probe)
        record["trial"] = run(directory, probe)
        print(json.dumps(record, indent=2))
