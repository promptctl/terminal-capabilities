"""M02.3. Host-side adapter from retained observations to unclassified client facts."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
FILES = ['evidence/E86b.json', 'foundations/builds/E28.json', 'foundations/builds/E28c.json',
         'foundations/builds/E28b.json']


def clients(live, wrapped, native):
    for row in live['rows']:
        sample = row['before']
        term, _, _, features = sample['client'].split('|')
        yield dict(version=live['version'], binary=live['binary'], term=term, visible=sample['visible'] == '1|1',
                   request=row['request'] or 'default', features=features, allowPassthrough=sample['option'])
    for row in wrapped['cases']:
        yield dict(version=row['version'], binary=row['binary_sha256'], term=row['description'],
                   visible=True, allowPassthrough=row['setting'])
    for row in native['cases']:
        yield dict(version=row['version'], binary=row['binary_sha256'], term=row['term'], visible=True,
                   request=row['feature_requested'], features=row['observed_client_features'])


if __name__ == '__main__':
    node, version, archive, package, output = sys.argv[1:]
    raw = {p: (ROOT/p).read_bytes() for p in FILES}
    live, wrapped, native, display = [json.loads(b) for b in raw.values()]
    inputs = [dict(client=host, identity=display['runs'][1]['version']) for host in clients(live, wrapped, native)]
    caller = Path('tmux_links.mjs')
    run = subprocess.run([node, caller], text=True, input=json.dumps(inputs), check=True,
                         timeout=10, capture_output=True)
    rows = [dict(request=req, result=result) for req, result in zip(inputs, json.loads(run.stdout), strict=True)]
    record = dict(question='Q02.1', method='M02.3', utc=datetime.now(timezone.utc).isoformat(), package=package,
                  sha256=archive, node=version, python=platform.python_version(), system=platform.platform(),
                  recorder=sha256(HERE.read_bytes()).hexdigest(), caller=sha256(caller.read_bytes()).hexdigest(),
                  controls={p: sha256(b).hexdigest() for p, b in raw.items()}, rows=rows,
                  exit=run.returncode, diagnostics=run.stderr)
    with open(output, 'x') as dest:
        print(json.dumps(record, indent=2), file=dest)
