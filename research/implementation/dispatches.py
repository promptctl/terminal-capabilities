"""Present the intercepted gestures to an isolated installed consumer."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import time


def run(node, version, archive, package, path, sources, method, caller):
    start = time.monotonic_ns()
    root = Path(__file__).resolve().parents[1]
    raw = {key: (root/key).read_bytes() for key in sources}
    script = Path(caller+'.mjs')
    trial = subprocess.run([node, script], input=json.dumps([json.loads(b) for b in raw.values()]).encode(),
                           timeout=15, capture_output=True, check=True)
    record = dict(utc=datetime.now(timezone.utc).isoformat(), question='Q31.1', method=method,
        python=platform.python_version(), system=platform.platform(), package=package, sha256=archive, node=version,
        controls={key: sha256(b).hexdigest() for key,b in raw.items()}, recorder=sha256(Path(sys.argv[0]).read_bytes()).hexdigest(),
        caller=sha256(script.read_bytes()).hexdigest(), exit=trial.returncode, diagnostics=trial.stderr.hex(),
        elapsed_ns=time.monotonic_ns()-start, cases=json.loads(trial.stdout))
    with Path(path).open('x') as output:
        json.dump(record, output, separators=(',', ':'))


if __name__ == '__main__':
    run(*sys.argv[1:], ['evidence/E106.json', 'evidence/E106b.json'], 'M31.1b', 'dispatches')
