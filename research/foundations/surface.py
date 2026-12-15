"""A private macOS kitty instance with its own process, child and optional pane."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty

PROFILE = ["remember_window_size=no", "initial_window_width=80c", "initial_window_height=24c",
           "background=#112233", "foreground=#e8d8c8", "macos_quit_when_last_window_closed=yes",
           "allow_remote_control=socket-only", "shell_integration=disabled", "confirm_os_window_close=0",
           "font_size=15", "window_padding_width=0", "cursor_blink_interval=0"]
CALIBRATION = b"\x1b[H\x1b[48;2;0;240;32m          \x1b[0m"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def emit(raw):
    if os.write(1, raw) != len(raw):
        raise RuntimeError("short terminal write")


def incoming(limit, grammar):
    start = time.monotonic_ns()
    raw = bytearray()
    while (left := limit - (time.monotonic_ns() - start) / 1e9) > 0:
        if not select.select([0], [], [], left)[0]:
            break
        part = os.read(0, 4096)
        if not part or len(raw) > 8192:
            raise RuntimeError("unbounded or closed input")
        raw.extend(part)
    if not re.fullmatch(grammar, raw):
        raise RuntimeError("unrelated input excluded")
    return bytes(raw)


def ask(request, grammar, seconds=.2):
    start = time.monotonic_ns()
    emit(request)
    answer = incoming(seconds, grammar)
    return {"sent": request.hex(), "reply": answer.hex(), "end_ns": time.monotonic_ns() - start}


@contextmanager
def owner(row):
    row.update(size=list(os.get_terminal_size(1)), term=os.environ["TERM"],
               foreground=os.tcgetpgrp(0) == os.getpgrp())
    if not row["foreground"] or os.ttyname(0) != os.ttyname(1):
        raise RuntimeError("expected foreground child")
    original = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        emit(b"\x1b[?25l\x1b[2J")
        yield
    finally:
        emit(b"\x1b[0m\x1b[?25h")
        termios.tcsetattr(0, termios.TCSAFLUSH, original)
        row["restored"] = termios.tcgetattr(0) == original


def screenshot(root):
    """Request an observation from outside this terminal, in its private directory."""
    from PIL import Image
    path = root / "pixels.png"
    (root / "request").touch()
    deadline = time.monotonic() + 4
    while not path.exists():
        if time.monotonic() > deadline:
            raise RuntimeError("no capture")
        time.sleep(.005)
    with Image.open(path) as im:
        screen = im.convert("RGB")
    path.unlink()
    return screen


def capture(root):
    """Only the new process's window is eligible."""
    import Quartz as q
    from PIL import Image
    pid = int((root / "owner").read_text())
    windows = [w for w in q.CGWindowListCopyWindowInfo(q.kCGWindowListOptionOnScreenOnly, 0)
               if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0]
    win, = windows
    raw = q.CGWindowListCreateImage(q.CGRectNull, q.kCGWindowListOptionIncludingWindow,
                                    win["kCGWindowNumber"], q.kCGWindowImageBoundsIgnoreFraming)
    if not raw:
        raise RuntimeError("no visible surface")
    return Image.frombytes("RGBA", (q.CGImageGetWidth(raw), q.CGImageGetHeight(raw)),
                           bytes(q.CGDataProviderCopyData(q.CGImageGetDataProvider(raw))),
                           "raw", "BGRA", q.CGImageGetBytesPerRow(raw)).convert("RGB")


def locate(image):
    from PIL import ImageChops
    r, g, b = image.split()
    diff = ImageChops.subtract(g, r)
    green = diff.point(lambda p: 255 if p > 110 else 0)
    box = green.getbbox()
    if box is None:
        raise ValueError(f"no reference stripe {image.size} {image.getextrema()} {diff.getextrema()}")
    x, y, right, bottom = box
    w, h = (right - x) // 10, bottom - y
    if not (4 <= w <= 80 and 1 < h/w < 4 and w*10 == right - x):
        raise ValueError(f"reference dimensions {right-x} by {bottom-y}")
    return x, y, w, h


def control(root, *args):
    return subprocess.check_output([(root / "kitten").read_text(), "@", "--to", "unix:" + str(root / "rc"),
                                    *args], text=True, timeout=4)


def launch(root, exe, script, route, row, args, timeout):
    (root / "kitten").write_text(str(exe.with_name("kitten")))
    command = [sys.executable, "-I", str(script), "--child", str(root), route, *args]
    sock = root / "tmux"
    if route == "tmux":
        config = root / "private.conf"
        config.write_text("set -g status off\nset -g allow-passthrough on\n"
                          "set -as terminal-features ',*:RGB:usstyle:hyperlinks'\n")
        command = [shutil.which("tmux"), "-S", str(sock), "-f", str(config),
                   "new-session", "-s", "study", *command]
    env = dict(HOME=str(root), PATH="/opt/homebrew/bin:/usr/bin:/bin", SHELL="/bin/sh",
               LANG="en_US.UTF-8", XDG_CONFIG_HOME=str(root), XDG_CACHE_HOME=str(root))
    kitty = [str(exe), "--config", "NONE", "--listen-on", "unix:" + str(root / "rc")]
    for value in PROFILE:
        kitty.extend(["-o", value])
    proc = subprocess.Popen(kitty + ["--", *command], env=env, cwd=root,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    (root / "owner").write_text(str(proc.pid))
    try:
        deadline = time.monotonic() + timeout
        while proc.poll() is None:
            if time.monotonic() > deadline:
                raise RuntimeError("host timeout")
            if (root / "request").exists():
                (root / "request").unlink()
                capture(root).save(root / "pending.png")
                (root / "pending.png").rename(root / "pixels.png")
            time.sleep(.005)
        row["host_exit"] = proc.returncode
    finally:
        if proc.poll() is None:
            if route == "tmux":
                subprocess.run(["tmux", "-S", sock, "kill-session", "-t", "study"], env=env,
                               capture_output=True, timeout=3)
            proc.terminate()
            proc.wait(timeout=3)
            row["terminated"] = True
        if (root / "sample").is_file():
            row["child"] = json.loads((root / "sample").read_bytes())
    if row["host_exit"] or "child" not in row or "failure" in row["child"]:
        raise RuntimeError("private host or child failed")


def run(question, method, observe, routes=("direct", "tmux"), timeout=20):
    script = Path(sys.argv[0]).resolve()
    if sys.argv[1] == "--child":
        root = Path(sys.argv[2])
        row = {}
        try:
            observe(root, sys.argv[3], row, *sys.argv[4:])
        except BaseException as error:
            row["failure"] = type(error).__name__
            if isinstance(error, (RuntimeError, ValueError)):
                row["control"] = str(error)[:120]
        finally:
            (root / "sample").write_text(json.dumps(row))
        return
    exe = Path(sys.argv[1]).resolve() / "Contents/MacOS/kitty"
    result = dict(question=question, method=method, utc=datetime.now(timezone.utc).isoformat(),
                  recorder_sha256=digest(script), harness_sha256=digest(__file__),
                  system=platform.mac_ver()[0], arch=platform.machine(), python=platform.python_version(),
                  build=subprocess.check_output([exe, "--version"], text=True).strip(),
                  binary_sha256=digest(exe), profile=PROFILE, runs={},
                  tmux=subprocess.check_output(["tmux", "-V"], text=True).strip())
    try:
        for route in routes:
            row = result["runs"][route] = {}
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                launch(Path(tmp), exe, script, route, row, sys.argv[2:], timeout)
            row["removed"] = not Path(tmp).exists()
    except BaseException as error:
        result["failure"] = type(error).__name__
        raise
    finally:
        print(json.dumps(result, indent=2))
