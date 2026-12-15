"""M07.3 — sample OSC 8 cell state in two macOS Alacritty release builds."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
FRAME = b"[\033]8;id=sample;https://synthetic.invalid/id\033\\there\033]8;;\033\\] [there]"
CONFIG = """window:
  dimensions:
    columns: 40
    lines: 8
  title: Synthetic link cells
  dynamic_title: false
env:
  TERM: xterm-256color
"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def child(destination):
    desc = os.environ["TERM"]
    info = subprocess.run(["/usr/bin/infocmp", "-x", desc], check=True, capture_output=True, timeout=3)
    metadata = {"term": desc, "terminfo_sha256": sha256(info.stdout).hexdigest(),
                "tty": os.isatty(1), "sent": os.write(1, FRAME)}
    destination.write_text(json.dumps(metadata))
    time.sleep(.35)


def sample(root, version):
    bundle = root / f"v{version}.app"
    image = root / f"Alacritty-v{version}.dmg"
    binary = bundle / "Contents/MacOS/alacritty"
    subprocess.run(["codesign", "--verify", "--deep", "--strict", bundle], check=True, timeout=10)
    result = {"image_sha256": digest(image), "binary_sha256": digest(binary),
              "version": subprocess.check_output([binary, "--version"], text=True, timeout=4).strip()}
    # [LAW:effects-at-boundaries] The renderer writes fixed filenames relative to its own working directory.
    with tempfile.TemporaryDirectory() as scratch:
        d = Path(scratch)
        cfg = d / "alacritty.yml"
        cfg.write_text(CONFIG)
        env = {"HOME": scratch, "XDG_CONFIG_HOME": scratch, "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}
        started = time.monotonic_ns()
        run = subprocess.run([binary, "--ref-test", "--config-file", cfg, "-e", sys.executable,
                              "-I", HERE, "--child", d / "child.json"],
                             cwd=d, env=env, capture_output=True, timeout=15)
        result.update(exit=run.returncode, elapsed_ns=time.monotonic_ns() - started)
        if run.returncode or not all((d / f).exists() for f in ("child.json", "alacritty.recording", "grid.json")):
            return {**result, "failed": "startup or missing dump",
                    "files": [f for f in ("child.json", "grid.json", "alacritty.recording") if (d / f).exists()]}
        grid = json.loads((d / "grid.json").read_bytes())
        rows = [row["inner"][:15] for row in grid["raw"]["inner"] if row["occ"]]
        result.update(child=json.loads((d / "child.json").read_bytes()),
                      recording_hex=(d / "alacritty.recording").read_bytes().hex(), rows=rows,
                      columns=grid["columns"], lines=grid["lines"], grid_sha256=digest(d / "grid.json"))
    return result


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        child(Path(sys.argv[2]))
    else:
        root = Path(sys.argv[1]).resolve()
        print(json.dumps({"question": "Q07.1", "method": "M07.3", "evidence": "E28b",
                          "utc": datetime.now(timezone.utc).isoformat(), "macOS": platform.mac_ver()[0],
                          "arch": platform.machine(), "recorder_sha256": digest(HERE),
                          "config": CONFIG, "source_hex": FRAME.hex(),
                          "runs": [sample(root, v) for v in ("0.10.1", "0.11.0")]}, indent=2))
