"""Launch the installed editor in an empty home with one temporary terminal extension."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

import Quartz as q
from PIL import Image, ImageChops

HERE = Path(__file__).resolve()
GUEST = HERE.with_name("guest.py")
EXTENSION = HERE.with_name("extension.cjs")


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def wait(condition, label, seconds=15):
    deadline = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > deadline:
            raise TimeoutError(label)
        time.sleep(.05)


def sample(pid, guest):
    windows = [w for w in q.CGWindowListCopyWindowInfo(q.kCGWindowListOptionOnScreenOnly, 0)
               if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0]
    window, = windows
    raw = q.CGWindowListCreateImage(q.CGRectNull, q.kCGWindowListOptionIncludingWindow,
                                    window["kCGWindowNumber"], q.kCGWindowImageBoundsIgnoreFraming)
    image = Image.frombytes("RGBA", (q.CGImageGetWidth(raw), q.CGImageGetHeight(raw)),
                            bytes(q.CGDataProviderCopyData(q.CGImageGetDataProvider(raw))),
                            "raw", "BGRA", q.CGImageGetBytesPerRow(raw))
    r, g, b, _ = image.split()
    mask = ImageChops.multiply(ImageChops.subtract(g, r).point(lambda p: 255 if p > 130 else 0),
                               ImageChops.subtract(g, b).point(lambda p: 255 if p > 100 else 0))
    return dict(marker=mask.histogram()[255], bounds=mask.getbbox(), window=list(image.size),
                child=json.loads(guest.read_bytes())["sizes"][-1][1])


def collect(root, app, row):
    row["version"] = json.loads((app / "Resources/app/package.json").read_bytes())["version"]
    dev, profile, guest = root / "extensions/local.host-observation-0.0.1", root / "profile", root / "guest.json"
    dev.mkdir(parents=True)
    manifest = dict(name="host-observation", publisher="local", version="0.0.1", engines={"vscode": "^1.90.0"},
                    activationEvents=["onStartupFinished"], main="./extension.cjs")
    (dev / "package.json").write_text(json.dumps(manifest))
    shutil.copy(EXTENSION, dev)
    (dev / "fixture.json").write_text(json.dumps(dict(root=str(root))))
    (profile / "User").mkdir(parents=True)
    (profile / "User/settings.json").write_text(json.dumps({
        "terminal.integrated.shellIntegration.enabled": False, "terminal.integrated.gpuAcceleration": "off",
        "terminal.integrated.profiles.osx": {"Study": {"path": sys.executable,
                                                      "args": ["-I", str(GUEST), str(root)]}},
        "terminal.integrated.defaultProfile.osx": "Study", "chat.disableAIFeatures": True,
        "terminal.integrated.enablePersistentSessions": False, "terminal.integrated.confirmOnExit": "never",
        "window.confirmBeforeClose": "never", "workbench.startupEditor": "none",
        "telemetry.telemetryLevel": "off", "update.mode": "none"}))
    env = dict(PATH="/opt/homebrew/bin:/usr/bin:/bin", HOME=str(root), TMPDIR=str(root),
               SHELL="/bin/zsh", ZDOTDIR=str(root), LANG="en_US.UTF-8")
    command = [app / "MacOS/Code", f"--user-data-dir={profile}", f"--extensions-dir={root}/extensions",
               "--skip-welcome", "--skip-release-notes", "--new-window", "--disable-updates"]
    proc = subprocess.Popen(command, env=env, cwd=root, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait(guest.exists, "guest")
        row["opened"] = (root / "opened").exists()
        time.sleep(1)
        (root / "query").touch()
        wait(lambda: "reply" in json.loads(guest.read_bytes()), "query", 3)
        row["before"] = sample(proc.pid, guest)
        (root / "resize").touch()
        wait((root / "resized").exists, "resize", 3)
        time.sleep(1.3)
        row["after"] = sample(proc.pid, guest)
    finally:
        (root / "end").touch()
        try:
            row["shutdown"] = proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            row["shutdown"] = proc.wait(timeout=3)
        row["opened"] = (root / "opened").exists()
        row["closed"] = (root / "closed").exists()
        if not row["closed"]:
            for log in profile.glob("logs/**/*.log"):
                for line in log.read_text(errors="replace").splitlines():
                    if "host-observation" in line or "extension.cjs" in line:
                        print(log.name, line.replace(str(root), "<temporary>")[:260], file=sys.stderr)
        if guest.exists():
            row["guest"] = json.loads(guest.read_bytes())


if __name__ == "__main__":
    record = dict(method="M13.5e", question="Q13.1", utc=datetime.now(timezone.utc).isoformat(),
                  system=platform.mac_ver()[0], arch=platform.machine(), recorder_sha256=digest(HERE),
                  guest_sha256=digest(GUEST), extension_sha256=digest(EXTENSION), code={})
    try:
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            collect(Path(tmp), Path("/Applications/Visual Studio Code.app/Contents"), record["code"])
    finally:
        record["removed"] = not Path(tmp).exists()
        print(json.dumps(record, indent=2))
