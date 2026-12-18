"""Run a session consumer against retained inputs from inside its private npm install."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve()


def run(question, method, files):
    node, version, archive, package, dest = sys.argv[1:]
    start = time.monotonic_ns()
    recorder = Path(sys.argv[0])
    caller = Path(recorder.stem+'.mjs')
    inputs = {key: (HERE.parents[1]/key).read_bytes() for key in files}
    trial = subprocess.run([node, caller], input=json.dumps([json.loads(b) for b in inputs.values()]).encode(),
                           timeout=20, capture_output=True, check=True)
    tools = [HERE, Path('probe-host.mjs')]
    record = dict(utc=datetime.now(timezone.utc).isoformat(), question=question, method=method,
        python=platform.python_version(), system=platform.platform(), package=package, sha256=archive, node=version,
        controls={k: sha256(v).hexdigest() for k,v in inputs.items()},
        tools={p.name: sha256(p.read_bytes()).hexdigest() for p in tools if p.is_file()},
        recorder=sha256(recorder.read_bytes()).hexdigest(), caller=sha256(caller.read_bytes()).hexdigest(),
        exit=trial.returncode, diagnostics=trial.stderr.hex(), elapsed_ns=time.monotonic_ns()-start,
        cases=json.loads(trial.stdout))
    with Path(dest).open('x') as output:
        json.dump(record, output, indent=2)
        output.write('\n')
