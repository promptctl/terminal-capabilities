"""M07.5b. Pass retained host strings and recorded response bytes to a private install."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
DISTROS = ('24.04', '26.04')
FILES = ['evidence/E09.json', 'evidence/E06.json', 'foundations/builds/E28b.json',
         'foundations/builds/E28e.json', *(f'foundations/linux/evidence/ubuntu-{v}/E23.json' for v in DISTROS)]


def cases():
    _, pane, builds, _, *hosts = [json.loads((ROOT/p).read_bytes()) for p in FILES]
    for run in builds['runs']:
        yield dict(executable=run['version'])
    for value in ['0.11.0 (8dbaa0c)', '0.11.1 (8dbaa0b)', '0.11.0 (8dbaa0b) fork', '0..11']:
        yield dict(executable='alacritty ' + value, hint=True)
    for host in hosts:
        row, = [r for r in host['runs'] if r['case'] == 'gnome-terminal-direct']
        frame = row['probe']['queries']['terminal_version']['response_hex']
        yield dict(frame=frame, responder=0)
        yield dict(frame=frame)
        for at in [0, 1]:
            yield dict(frame=frame, responder=at, pane=True)
    item, = [r for r in pane['cases'] if r['case'] == 'tmux-inside-screen']
    probe, = [r for r in item['child']['probes'] if r['name'] == 'xtversion']
    yield dict(frame=probe['reply_hex'].replace(' ', ''), responder=0, pane=True)


if __name__ == '__main__':
    node, version, sha, package, dest = sys.argv[1:]
    inputs = list(cases())
    caller = Path('identity.mjs')
    run = subprocess.run([node, caller], input=json.dumps(inputs), text=True, capture_output=True,
                         timeout=10, check=True)
    rows = [dict(request=request, result=result)
            for request, result in zip(inputs, json.loads(run.stdout), strict=True)]
    record = dict(question='Q07.1', method='M07.5b', utc=datetime.now(timezone.utc).isoformat(),
                  package=package, sha256=sha, node=version, python=platform.python_version(),
                  system=platform.platform(), recorder=sha256(HERE.read_bytes()).hexdigest(),
                  caller=sha256(caller.read_bytes()).hexdigest(),
                  controls={p: sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES},
                  rows=rows, exit=run.returncode, diagnostics=run.stderr)
    with open(dest, 'x') as dest:
        json.dump(record, dest, indent=2)
        dest.write('\n')
