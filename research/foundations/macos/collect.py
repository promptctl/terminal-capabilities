"""Drive isolated native sessions. Click only in the new, intercepting WezTerm process."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
import child

PROFILE = r"""
local wezterm = require "wezterm"
wezterm.on("open-uri", function(window, pane, uri)
  local f = assert(io.open(wezterm.config_dir .. "/hits", "a"))
  f:write(uri, "\n")
  f:close()
  return false
end)
return {
  enable_tab_bar=false, check_for_updates=false, exit_behavior="Close",
  quit_when_all_windows_are_closed=true, initial_cols=80, initial_rows=24,
  font_size=18, hyperlink_rules={}, window_padding={left=0,top=0,right=0,bottom=0},
  mouse_bindings={{event={Up={streak=1,button="Left"}}, mods="NONE",
                   action=wezterm.action_callback(function(window, pane)
                     local f = assert(io.open(wezterm.config_dir .. "/hits", "a"))
                     f:write("click\n")
                     f:close()
                     window:perform_action(wezterm.action.OpenLinkAtMouseCursor, pane)
                   end)},
                  {event={Up={streak=1,button="Left"}}, mods="SHIFT",
                   action=wezterm.action_callback(function(window, pane)
                     local f = assert(io.open(wezterm.config_dir .. "/hits", "a"))
                     f:write("click\n")
                     f:close()
                     window:perform_action(wezterm.action.OpenLinkAtMouseCursor, pane)
                   end)}},
}
"""


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def screen(pid):
    import Quartz as q
    from PIL import Image
    windows = [w for w in q.CGWindowListCopyWindowInfo(q.kCGWindowListOptionOnScreenOnly, 0)
               if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0]
    win, = windows
    bounds = win["kCGWindowBounds"]
    raw = q.CGWindowListCreateImage(q.CGRectNull, q.kCGWindowListOptionIncludingWindow,
                                    win["kCGWindowNumber"], q.kCGWindowImageBoundsIgnoreFraming)
    if not raw:
        raise RuntimeError("private window not readable")
    image = Image.frombytes("RGBA", (q.CGImageGetWidth(raw), q.CGImageGetHeight(raw)),
                            bytes(q.CGDataProviderCopyData(q.CGImageGetDataProvider(raw))),
                            "raw", "BGRA", q.CGImageGetBytesPerRow(raw))
    return image, bounds, win['kCGWindowNumber']


def activation(root, pid, row, route):
    import Quartz as q
    from PIL import ImageChops
    image, bounds, number = screen(pid)
    r, g, b, _ = image.split()
    mask = ImageChops.subtract(g, r).point(lambda p: 255 if p > 160 else 0)
    x, y, right, bottom = mask.getbbox()
    w, h = (right - x) / 10, bottom - y
    row.update(cell=[w, h], dimensions=list(image.size), clicks=[])
    if not 4 < w < 80 or not 1 < h / w < 4 or abs(image.width - w * 80) > 10:
        raise RuntimeError("unmatched marker")
    row["blank_rgb_range"] = [hi - lo for lo, hi in image.crop(
        (x, y + 7*h, x + 20*w, y + 8*h)).getextrema()[:3]]
    red = ImageChops.subtract(r, g)
    row["underline"] = []
    for col in (0, 5, 10, 15):
        patch = red.crop((x + col*w, y + 4*h, x + (col+5)*w, y + 5*h))
        row["underline"].append([sum(v > 80 for v in patch.crop((0, i, patch.width, i+1)).get_flattened_data())
                                 for i in range(patch.height)])
    import AppKit
    import ApplicationServices as ax
    app = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    row['activated'] = bool(app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps))
    time.sleep(.25)
    scale = image.width / bounds["Width"]
    for label, col, line in [("neighbour", 0, 1), ("label", 3, 1), ("right", 6, 1),
                             ("escaped", 3, 2), ("fallback", 8, 3), ("again", 0, 1)]:
        pos = (bounds["X"] + (x + w*(col + .5))/scale, bounds["Y"] + (y + h*(line + .5))/scale)
        # Only click at a known fixture cell in our foreground window.
        previous = q.CGEventGetLocation(q.CGEventCreate(None))
        for event in (q.kCGEventMouseMoved, q.kCGEventLeftMouseDown, q.kCGEventLeftMouseUp):
            front = app.isActive()
            error, element = ax.AXUIElementCopyElementAtPosition(ax.AXUIElementCreateSystemWide(), *pos, None)
            hit = not error and ax.AXUIElementGetPid(element, None) == (0, pid)
            if not (front and hit):
                raise RuntimeError(f"lost private window: {front=} {hit=} {error=}")
            click = q.CGEventCreateMouseEvent(None, event, pos, q.kCGMouseButtonLeft)
            q.CGEventSetIntegerValueField(click, q.kCGMouseEventClickState, 1)
            q.CGEventSetFlags(click, 0 if route == "calibrate" else q.kCGEventFlagMaskShift)
            q.CGEventPost(q.kCGSessionEventTap, click)
            time.sleep(.08)
        if route != "calibrate":
            move = q.CGEventCreateMouseEvent(None, q.kCGEventMouseMoved, pos, q.kCGMouseButtonLeft)
            q.CGEventSetFlags(move, 0)
            q.CGEventPost(q.kCGSessionEventTap, move)
        if tuple(q.CGEventGetLocation(q.CGEventCreate(None))) == pos:
            q.CGWarpMouseCursorPosition(previous)
        time.sleep(.45)
        log = root / "hits"
        hits = log.read_text().splitlines() if log.exists() else []
        if any(uri not in ("click", child.URL.decode()) for uri in hits):
            raise RuntimeError("unexpected target")
        row["clicks"].append([label, hits])
        log.write_text("")


def launch(app, name, root, result):
    with (app / "Contents/Info.plist").open("rb") as file:
        meta = plistlib.load(file)
    exe = app / "Contents/MacOS" / meta["CFBundleExecutable"]
    result.update(build=meta["CFBundleShortVersionString"], binary_sha256=digest(exe))
    command = [sys.executable, "-I", str(child.HERE), "direct", str(root), shutil.which("tmux")]
    proc = None
    if name == "wezterm":
        result["build"] = subprocess.check_output([exe.with_name("wezterm"), "--version"], text=True).strip()
        config = root / "wezterm.lua"
        config.write_text(PROFILE)
        env = dict(PATH="/opt/homebrew/bin:/usr/bin:/bin", HOME=str(root), XDG_RUNTIME_DIR=str(root),
                   XDG_CONFIG_HOME=str(root), XDG_CACHE_HOME=str(root))
        proc = subprocess.Popen([exe, "--config-file", config, "start", "--always-new-process",
                                 "--no-auto-connect", "--cwd", root, "--", *command],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, env=env)
    elif name == "warp":
        config = root / ".config/warp-terminal"
        config.mkdir(parents=True)
        shell = root / "zsh"
        shell.write_text("#!/bin/sh\nexec " + shlex.join(command) + "\n")
        shell.chmod(0o700)
        (root / ".zshrc").write_text("exec " + shlex.join(command) + "\n")
        (root / ".bashrc").write_text("exec " + shlex.join(command) + "\n")
        (config / "settings.toml").write_text('[session]\nstartup_shell_override = "' + str(shell) + '"\n')
        env = dict(HOME=str(root), CFFIXED_USER_HOME=str(root), XDG_CONFIG_HOME=str(root / ".config"),
                   SHELL=str(shell), ZDOTDIR=str(root), PATH="/opt/homebrew/bin:/usr/bin:/bin")
        proc = subprocess.Popen([exe], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result["private_startup"] = True
    elif name == "ghostty":
        subprocess.run(["open", "-na", app, "--args", "--config-default-files=false",
                        "--window-save-state=never", "--shell-integration=none", "--window-width=80",
                        "--window-height=24", "-e", *command], check=True, timeout=8)
    elif name in ("terminal", "iterm"):
        action = ('tell application "Terminal" to do script ("exec " & item 1 of argv)'
                  if name == "terminal" else
                  'tell application "iTerm2" to create window with default profile command (item 1 of argv)')
        script = "on run argv\n" + action + "\nend run"
        subprocess.run(["osascript", "-e", script, shlex.join(command)], stdout=subprocess.DEVNULL,
                       timeout=8, check=True)
    else:
        raise ValueError(name)
    try:
        paths = ("calibrate", "direct", "tmux") if name == "wezterm" else ("direct", "tmux")
        for route in paths:
            child.wait(root / (route + ".ready"), 10)
            time.sleep(.45)
            if name == "wezterm":
                surface = result.setdefault("surface", {})[route] = {}
                try:
                    activation(root, proc.pid, surface, route)
                except Exception as exc:
                    surface["failure"] = type(exc).__name__
                    print("screen", repr(exc), file=sys.stderr)
            (root / (route + ".observed")).touch()
        child.wait(root / "direct.json", 4)
    finally:
        if proc:
            try:
                result["host_exit"] = proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.terminate()
                result["host_exit"] = proc.wait(timeout=3)
                result["terminated"] = True
        for route in ("direct", "tmux"):
            file = root / (route + ".json")
            if file.exists():
                result[route] = json.loads(file.read_bytes())


def main():
    record = dict(question="Q13.1", method="M13.1c", utc=datetime.now(timezone.utc).isoformat(),
                  recorder_sha256=digest(HERE), child_sha256=digest(child.HERE),
                  system=platform.mac_ver()[0], python=platform.python_version(),
                  build=subprocess.check_output(["sw_vers", "-buildVersion"], text=True).strip(),
                  arch=platform.machine(), tmux=subprocess.check_output(["tmux", "-V"], text=True).strip(),
                  profile=PROFILE, stimulus=child.PATCH.hex(), hosts={})
    try:
        for arg in sys.argv[1:]:
            name, path = arg.split("=", 1)
            row = record["hosts"][name] = {}
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                try:
                    launch(Path(path).resolve(), name, Path(tmp), row)
                except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                    row["failure"] = type(error).__name__
                    print(name, type(error).__name__, file=sys.stderr)
    finally:
        print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
