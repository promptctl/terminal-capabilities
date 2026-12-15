"""Bind controlled interleavings to the same installed archive and observed client set."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == '__main__':
    node, version, sha, package, directory = sys.argv[1:]
    root = Path(directory)
    audience = root / 'E66b.json'
    profiles = json.loads(audience.read_bytes())
    if profiles['sha256'] != sha:
        raise RuntimeError('Different audience archive')
    trial, = [t for t in profiles['trials'] if t['kind'] == 'tmux' and len(t['members']) == 2]
    for key, question, method, payload in [('E65', 'Q06.1', 'M06.5', {}),
                                           ('E66', 'Q08.1', 'M08.4', dict(clients=trial['report']['clients']))]:
        run = subprocess.run([node, 'adopters.mjs'], timeout=6, check=True, capture_output=True,
                             input=json.dumps(payload).encode())
        record = dict(question=question, method=method, utc=datetime.now(timezone.utc).isoformat(),
                      package=package, sha256=sha, node=version, python=platform.python_version(),
                      system=platform.platform(), recorder=digest(__file__), caller=digest('adopters.mjs'),
                      result=json.loads(run.stdout), diagnostics=run.stderr.hex(), exit=run.returncode)
        if payload:
            record['audience'] = digest(audience)
        else:
            tool = Path(__file__).resolve().parents[1]/'display/adopt-grid.mjs'
            outputs = [row['output'] for row in record['result']]
            record['observer'] = digest(tool)
            record['engine'] = json.loads((tool.parent / 'node_modules/@xterm/headless/package.json').read_bytes())['version']
            record['screens'] = json.loads(subprocess.check_output([node, tool], timeout=5,
                                             input=json.dumps(outputs).encode()))
        with (root / (key + '.json')).open('x') as stream:
            json.dump(record, stream, indent=2)
            stream.write('\n')
