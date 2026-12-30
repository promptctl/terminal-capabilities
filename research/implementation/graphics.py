"""M10.5b. Compare the public graphics detector against retained receiver controls."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run
from kitty_scroll_read import read as placements

FILES = [f'evidence/{name}.json' for name in ('E72','E73d','E74')]

if __name__ == '__main__':
    measured = placements(json.loads((Path(__file__).resolve().parents[1]/FILES[1]).read_bytes()))
    source = measured['surfaces']['kitty']
    os.environ['TC_GRAPHICS_RASTER'] = json.dumps(source if 'excluded' not in source else {})
    run('Q10.1','M10.5b',FILES)
