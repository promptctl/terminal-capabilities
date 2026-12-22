"""Run one installed editor with the system description and an isolated widget."""
import curses
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def run(question, method, names, terms=('xterm-256color',), files=(), helpers=()):
    node, version, archive, package, dest = sys.argv[1:]
    recorder = Path(sys.argv[0])
    caller = Path(recorder.stem+'.mjs')
    display = ROOT/'display'
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()
    descriptions = {}
    for term in terms:
        # setupterm caches the first database in this process.
        raw = subprocess.check_output([sys.executable, '-IB', __file__, term, *names.split()])
        descriptions[term] = json.loads(raw)
    facts = dict(descriptions=descriptions, records=[json.loads((ROOT/f).read_bytes()) for f in files])
    start = time.monotonic_ns()
    trial = subprocess.run([node, caller, display], input=json.dumps(facts).encode(), timeout=60,
                           capture_output=True)
    if trial.returncode:
        raise ValueError(trial.stderr.decode())
    record = dict(question=question, method=method, node=version, package=package, sha256=archive,
                  utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                  system=platform.platform(), elapsed_ns=time.monotonic_ns()-start, descriptions=descriptions,
                  tools={f.name: digest(f) for f in [Path(__file__), Path('widget.mjs'), *map(Path, helpers)]},
                  recorder=digest(recorder), caller=digest(caller), exit=trial.returncode,
                  diagnostics=trial.stderr.hex(), controls={p: digest(ROOT/p) for p in ['display/package-lock.json', *files]},
                  result=json.loads(trial.stdout))
    with Path(dest).open('x') as out:
        json.dump(record, out, indent=2, ensure_ascii=False)
        out.write('\n')


if __name__ == '__main__':
    curses.setupterm(sys.argv[1], 1)
    def capability(name):
        entry = curses.tigetstr(name)
        return entry.decode('latin1') if entry is not None else {'status': 'unavailable'}
    print(json.dumps({name: capability(name) for name in sys.argv[2:]}))
