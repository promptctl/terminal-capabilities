"""Use independent receiver observations as input to a caller installed from the archive."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from image_animation_read import CONTROL, load, native
from session_trial import run

if __name__ == "__main__":
    os.environ["TC_ANIMATION_WITNESS"] = json.dumps(native(load(CONTROL)))
    run("Q10.1","M10.8b",["evidence/E166.json"])
