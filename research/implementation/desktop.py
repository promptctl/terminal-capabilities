"""M13.6. Private composited desktop on a disposable Actions runner."""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import io
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import termios
import tty
import tempfile
import time

from PIL import Image
from Xlib import X, display

HERE = Path(__file__).resolve()
PROBE = HERE.parents[1] / "foundations/linux/probe.py"
sys.path.insert(0, str(PROBE.parent))
from host_actions import window_geometry

APPS = ("gnome-terminal", "konsole", "kitty", "ptyxis", "alacritty")


def command(*argv):
    return subprocess.check_output(argv, timeout=4, stderr=subprocess.DEVNULL).decode().strip()


def clients(server):
    item = server.screen().root.get_full_property(server.intern_atom("_NET_CLIENT_LIST"), X.AnyPropertyType)
    return set(map(int, item.value)) if item else set()


def launch(app, title, child, pixels):
    shell = ["sh", "-c", "exec " + shlex.join(child)]
    if app == "kitty":
        suffix = "" if pixels else "c"
        return [app, "--class", "C8-" + title, "--title", title, "--override",
                "initial_window_width=80" + suffix, "--override", "initial_window_height=24" + suffix, "--", *shell]
    if app == "alacritty":
        return [app, "--class", "C8-" + title + ",C8-" + title, "--option", "window.dimensions.columns=80",
                "--option", "window.dimensions.lines=24", "-e", *shell]
    if app == "konsole":
        return [app, "--separate", "--nofork", "--title", title, "-e", *shell]
    if app == "ptyxis":
        return [app, "--standalone", "--new-window", "--title=" + title, "--execute", shlex.join(child)]
    return [app, "--wait", "--window", "--title=" + title, "--geometry=80x24", "--", *shell]


def raster(window, geometry, composite):
    # [LAW:effects-at-boundaries] Only the identified client's rectangle is measured.
    x, y, w, h = [geometry[k] for k in ("x", "y", "width", "height")]
    if x < 0 or y < 0 or x+w > 1600 or y+h > 1000:
        return {"error": "outside-display"}
    source = ["root", "-crop", f"{w}x{h}+{x}+{y}", "+repage"] if composite else [window]
    raw = subprocess.check_output(["import", "-window", *source, "png:-"], timeout=3, stderr=subprocess.DEVNULL)
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    result = {"size": list(image.size)}
    for name, colour in [("blue", (27, 77, 115)), ("gold", (250, 190, 70))]:
        mask = Image.new("L", image.size)
        mask.putdata([int(c == colour) for c in image.getdata()])
        result[name] = {"count": mask.histogram()[1], "bounds": mask.getbbox()}
    return result


def inspect(server, wid, title, row):
    name = command("xdotool", "getwindowname", wid)
    row.update(exact_title=name == title, contains_marker=title in name)
    command("xdotool", "windowactivate", "--sync", wid)
    time.sleep(.35)
    before = row["before"] = window_geometry(wid)
    # [LAW:verifiable-goals] Resolve the client origin independently of window decorations.
    info = command("env", "LC_ALL=C", "xwininfo", "-id", wid)
    coords = re.findall(r"Absolute upper-left ([XY]):\s*(-?\d+)", info)
    if [key for key, _ in coords] != ["X", "Y"]:
        raise ValueError("missing client coordinates")
    absolute = row["absolute"] = {**before, **{k.lower(): int(v) for k, v in coords}}
    for source in ("client", "composite", "aligned"):
        try:
            row[source] = raster(wid, absolute if source == "aligned" else before, source != "client")
        except (OSError, subprocess.SubprocessError) as exc:
            row[source] = {"error": type(exc).__name__}
    command("xdotool", "windowsize", wid, "1100", "700")
    time.sleep(.2)
    row["after"] = window_geometry(wid)
    row["focused"] = int(command("xdotool", "getactivewindow")) == int(wid) and int(wid) in clients(server)
    if row["focused"]:
        command("xdotool", "key", "--clearmodifiers", "x")
        row["sent"] = "78"


def settled_child(case, result, ready):
    from probe import collect, query
    # [LAW:verifiable-goals] The same foreground writer observes both intervals, after the original read closes.
    os.environ["C8_CASE"] = case
    record = collect(result, case, 5500, ready)
    before = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        record["settled"] = dict(foreground=os.getpgrp() == os.tcgetpgrp(0),
                                 cpr=query(0, "settled", b"\x1b[3;7H\x1b[6n"))
    finally:
        termios.tcsetattr(0, termios.TCSANOW, before)
    record["settled"]["restored"] = termios.tcgetattr(0) == before
    result.write_text(json.dumps(record))


def trial(server, app, layer, pixels=False, settled=False):
    case = app + "-" + layer + ("-pixels" if pixels else "")
    start = time.monotonic_ns()
    row = dict(case=case, app=app, layer=layer)
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        home = Path(folder)
        ready, result = home / "ready", home / "result"
        env = dict(os.environ, HOME=folder, XDG_CONFIG_HOME=str(home / "config"), XDG_CACHE_HOME=str(home / "cache"))
        child = [sys.executable, "-I", str(PROBE), "--case", case, "--ready-file", str(ready),
                 "--output", str(result), "--input-wait-ms", "5500"]
        if settled:
            child = [sys.executable, "-IB", str(HERE), "--child", case, str(result), str(ready)]
        mux = ["tmux", "-S", str(home / "mux"), "-f", "/dev/null"]
        if layer == "tmux":
            child = [*mux, "new-session", "-s", "desktop", *child]
        title = "C8_READY_" + case
        baseline = clients(server)
        cmd = ["dbus-run-session", "--", *launch(app, title, child, pixels)]
        with subprocess.Popen(cmd, env=env, cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
            try:
                deadline = time.monotonic() + 12
                while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(.05)
                row["ready"] = ready.exists()
                opened = clients(server) - baseline
                row["new_windows"] = len(opened)
                # [LAW:verifiable-goals] One launcher at a time. A changed title alone cannot identify a child.
                if row["ready"] and len(opened) == 1:
                    inspect(server, str(next(iter(opened))), title, row)
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                row["observer_error"] = type(exc).__name__
            finally:
                try:
                    row["exit"] = process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    row["exit"] = process.wait(timeout=3)
        row["closed"] = not (clients(server) - baseline)
        if layer == "tmux":
            row["pane_remaining"] = bool((home / "mux").exists() and
                                         subprocess.run([*mux, "has-session", "-t", "desktop"],
                                                        capture_output=True, timeout=3).returncode == 0)
            if row["pane_remaining"]:
                subprocess.run([*mux, "kill-session", "-t", "desktop"], timeout=3, check=True)
        if result.exists():
            row["child"] = json.loads(result.read_bytes())
    row["elapsed_ns"] = time.monotonic_ns() - start
    print(case, row.get("ready"), row.get("sent"), row.get("exit"), flush=True)
    return row


def main(directory, settled):
    directory.mkdir()
    record = dict(question="Q13.1", method="M13.6", utc=datetime.now(timezone.utc).isoformat(),
                  runner=os.environ["ImageOS"], run=os.environ["GITHUB_RUN_ID"],
                  recorder_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest(), trials=[])
    with ExitStack() as stack:
        server = display.Display()
        stack.callback(server.close)
        for argv in (["openbox", "--sm-disable"], ["xcompmgr", "-n"]):
            proc = stack.enter_context(subprocess.Popen(argv))
            stack.callback(proc.terminate)
        # [LAW:no-ambient-temporal-coupling] Both desktop owners must be ready before the first launch.
        atom = server.intern_atom("_NET_WM_CM_S0")
        check = server.intern_atom("_NET_SUPPORTING_WM_CHECK")
        until = time.monotonic() + 10
        while True:
            record["compositor"] = bool(server.get_selection_owner(atom))
            owner = server.screen().root.get_full_property(check, X.AnyPropertyType)
            record["wm"] = bool(owner and len(owner.value) and owner.value[0])
            if record["compositor"] and record["wm"]:
                break
            if time.monotonic() >= until:
                raise RuntimeError(f"unverified desktop: compositor={record['compositor']} wm={record['wm']}")
            time.sleep(.05)
        applications = [a for a in APPS if shutil.which(a)]
        record["packages"] = {a: command("dpkg-query", "-W", "-f=" + "$" + "{Version}", a)
                              for a in applications + ["tmux", "xvfb", "openbox", "xcompmgr"]}
        record["aligned"] = True
        record["settled"] = settled
        for app in applications:
            if settled:
                if app in ("gnome-terminal", "kitty", "ptyxis"):
                    record["trials"].append(trial(server, app, "direct", settled=True))
                continue
            for layer in ("direct", "tmux"):
                record["trials"].append(trial(server, app, layer))
            if app == "kitty":
                record["trials"].append(trial(server, app, "direct", True))
        record["still_composited"] = bool(server.get_selection_owner(atom))
    record["desktop_closed"] = True
    (directory / "E46.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        settled_child(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        main(Path(sys.argv[1]), "--settled" in sys.argv[2:])
