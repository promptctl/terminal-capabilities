"""Record the live viewer trial in the current isolated npm installation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from kitty_scroll_read import read as kitty_pixels
from previews_read import read as widget_pixels


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    node, version, archive, package, destination = sys.argv[1:]
    evidence = {name: ROOT / "evidence" / (name + ".json") for name in ("E73d", "E74", "E164")}
    kitty = kitty_pixels(json.loads(evidence["E73d"].read_bytes()))
    widget_pixels(json.loads(evidence["E74"].read_bytes()))
    expected = {"query":"absent", "placed":"placed", "scrolled":"scrolled", "deleted":"absent"}
    if any(kitty["surfaces"].get(observer) != {"normal":expected, "quiet":expected}
           for observer in ("kitty","quartz")):
        raise ValueError("Native precondition lacked calibrated placement or cleanup")
    trials = [{"operation":operation, "observer":"pixels", "result":"observed"} for operation in (
        "image.kitty.inline", "image.kitty.place", "image.kitty.scroll", "image.kitty.delete")]
    env = {**os.environ, "TC_VIEWER_TRIALS":json.dumps(trials), "TC_VIEWER_RESEARCH":str(ROOT)}
    app = env.get("TC_KITTY_APP", "/Applications/kitty.app")
    native = json.loads(subprocess.check_output(["uv", "run", "--no-project", "--python", "3.13",
        "--with", "pyobjc-framework-Quartz==13.1", "--with", "pillow==13.0.0",
        "python", "-IB", str(HERE / "viewer_native.py"), app, node, "viewer_native.mjs"], env=env, timeout=65))
    widget = json.loads(subprocess.check_output([node,"viewer_widget.mjs"], env=env, timeout=30))
    record = dict(question="Q10.1", method="M10.7", archive=archive, node=version, package=package,
        evidence={name:digest(path) for name,path in evidence.items()},
        instruments={name:digest(HERE/name) for name in ("viewer_trial.py","viewer_native.py","viewer_native.mjs","viewer_widget.mjs")},
        native=native, widget=widget)
    with Path(destination).open("x") as handle:
        json.dump(record,handle,indent=2)
        handle.write("\n")


if __name__ == "__main__":
    run()
