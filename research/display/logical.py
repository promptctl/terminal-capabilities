"""M09.2. Hold identical UTF-8 output at two independent PTY boundaries."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import capture

ROWS = ["CTRL:x\u0378\u0379x", "سس", "س\u200cس", "CLEAR"]
MIXED = "[Aب12سZ]"
FRAME = ("\x1b[2J\x1b[H" + "\r\n".join(ROWS) + "\x1b[5;77H" + MIXED + "\x1b[8;1H]END").encode()


def run(route):
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch).resolve()
        cmd = [sys.executable, "-IB", str(HERE), str(root)]
        if route == "tmux":
            config = root / "tmux.conf"
            config.write_text("set -g status off\nset -g set-clipboard off\n")
            cmd = ["tmux", "-u", "-S", str(root / "s"), "-f", str(config), "new-session", *cmd]
        result = capture.frame(root, cmd)
    return dict(result, removed=not root.exists())


if len(sys.argv) == 2:
    capture.STIMULUS = FRAME
    sys.argv.insert(1, "emit")
    capture.emit()
else:
    import fontTools
    from fontTools.ttLib import TTFont

    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    font = Path("/System/Library/Fonts/Menlo.ttc")
    with TTFont(font, fontNumber=0) as face:
        cmap = face.getBestCmap()
        coverage = {c: cmap.get(ord(c)) for c in "x\u0378\u0379س"}
    print(json.dumps(dict(question="Q09.2", method="M09.2", utc=datetime.now(timezone.utc).isoformat(),
                          collector=digest(HERE), harness=digest(Path(capture.__file__)),
                          font_sha256=digest(font), coverage=coverage, fonttools=fontTools.__version__,
                          tmux=subprocess.check_output(["tmux", "-V"], text=True).strip(),
                          rows=ROWS, mixed=MIXED, stimulus=FRAME.hex(),
                          runs={route: run(route) for route in ("direct", "tmux")})))
