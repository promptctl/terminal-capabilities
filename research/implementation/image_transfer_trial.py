"""M10.6b. Compare an installed image selector with retained independent outcomes."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run
from image_transfer_read import NATIVE, WIDGET, load, native, widget

if __name__ == "__main__":
    os.environ["TC_TRANSFER_PAINT"] = json.dumps({"native": native(load(NATIVE)), "widget": widget(load(WIDGET))})
    run("Q10.1", "M10.6b", ["evidence/E164.json", "evidence/E74.json"])
