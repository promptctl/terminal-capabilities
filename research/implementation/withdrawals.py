"""M29.1. Freeze 0.20.0 and collect the installed caller's before and after decisions."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import HERE, ROOT, digest
from tmux_links import clients

FILES = ['evidence/E86b.json', 'foundations/builds/E28b.json']


def treatments():
    grid, display = [json.loads((ROOT/file).read_bytes()) for file in FILES]
    hosts = list(clients(grid, {'cases': []}, {'cases': []}))
    old, new = [run['version'] for run in display['runs']]
    cases = [dict(id='alacritty/0.11.0/osc8.parser', identity=name) for name in [new, old]]
    for point, indices in [('passthrough.delivery/on', [1, 0]), ('native.delivery/on/true', [3, 2])]:
        cases.extend(dict(id='tmux/3.8a/'+point, identity=new, client=hosts[i]) for i in indices)
    return dict(payload=grid['frame'], cases=cases)


def collect(node, version, archive, package, output):
    baseline = package == '0.20.0'
    inputs = dict(cases=[]) if baseline else treatments()
    caller = Path('withdrawals.mjs')
    run = subprocess.run([node, caller], text=True, input=json.dumps(inputs), check=True,
                         timeout=10, capture_output=True)
    record = dict(question='Q29.1', method='M29.1', utc=datetime.now(timezone.utc).isoformat(), package=package,
                  sha256=archive, node=version, python=platform.python_version(), system=platform.platform(),
                  recorder=digest(Path(__file__)), caller=digest(caller),
                  controls={} if baseline else {p: digest(ROOT/p) for p in FILES}, inputs=inputs,
                  exit=run.returncode, diagnostics=run.stderr, **json.loads(run.stdout))
    with open(output, 'x') as dest:
        print(json.dumps(record, indent=2), file=dest)


if __name__ == '__main__':
    collect(*sys.argv[1:])
