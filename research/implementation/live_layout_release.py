"""M09.4c. Use the original M09.4b instrument and index both questions for the release run."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(__file__).resolve()
with tempfile.TemporaryDirectory() as scratch:
    path = Path(scratch)/'trial.json'
    subprocess.run([sys.executable, '-IB', source.with_name('live_layout.py'), *sys.argv[1:-1], path], check=True)
    record = json.loads(path.read_bytes())
record.update(method='M09.4c', questions=['Q09.2', 'Q16.1'], launcher=sha256(source.read_bytes()).hexdigest())
with Path(sys.argv[-1]).open('x') as out:
    json.dump(record, out, indent=2, ensure_ascii=False)
    out.write('\n')
