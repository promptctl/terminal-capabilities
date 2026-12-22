"""M14.7b. Change only the address and upward-scroll encoding from E143."""
import curses
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve()
root = here.parents[1]
original = root/'evidence/E143.json'
sources = [root/'clients.py', here.with_name('region_pane.py')]
curses.setupterm('xterm-256color', 1)
frames = json.loads(original.read_bytes())['result']['cases']['up']['pane']['frames']
delete = curses.tigetstr('dl1').decode()
assert frames['moved'].endswith('\x1b[5;1H\n')
frames['moved'] = frames['moved'].removesuffix('\x1b[5;1H\n') + '\x1b[2;1H' + delete
with tempfile.TemporaryDirectory() as directory:
    for path in sources:
        shutil.copyfile(path, Path(directory)/path.name)
    trial = subprocess.check_output([sys.executable, '-IB', 'region_pane.py'], input=json.dumps(frames).encode(),
                                    cwd=directory, timeout=15)
with Path(sys.argv[1]).open('x') as out:
    json.dump(dict(question='Q14.1', method='M14.7b', utc=datetime.now(timezone.utc).isoformat(),
                   tmux=subprocess.check_output(['tmux', '-V'], text=True).strip(), frames=frames,
                   tools={p.name: sha256(p.read_bytes()).hexdigest() for p in [here, original, *sources]},
                   result=json.loads(trial)), out, indent=2)
    out.write('\n')
