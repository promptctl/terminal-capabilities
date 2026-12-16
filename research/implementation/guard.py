"""M29.1. Retain the missing compile condition at E09's exact tmux source revision."""
from datetime import datetime, timezone
from hashlib import sha1, sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve()
E09 = HERE.parents[1]/'evidence/E09.json'


def source(tags):
    pair, = [p for p in tags['pairs'] if p['path'] == 'tty-features.c']
    build, = [v for v in pair['versions'] if v['tag'] == '3.4']
    return f"https://raw.githubusercontent.com/{pair['repo']}/{build['commit']}/{pair['path']}", build


def extract(raw, build):
    # [LAW:verifiable-goals] Confirm the whole file before retaining a narrow excerpt.
    blob = sha1(b'blob %d\0' % len(raw)+raw).hexdigest()
    if sha256(raw).hexdigest() != build['sha256'] or blob != build['blob']:
        raise ValueError('E09 source mismatch')
    lines = raw.decode().splitlines()
    at, = [i for i, line in enumerate(lines) if '*:Hls=' in line]
    start = max(i for i, line in enumerate(lines[:at]) if line.startswith('#if '))
    if lines[at+1] != '#endif':
        raise ValueError('unexpected guard boundary')
    return dict(blob=blob, sha256=build['sha256'], first=start+1, lines=lines[start:at+2])


if __name__ == '__main__':
    url, build = source(json.loads(E09.read_bytes()))
    raw = subprocess.check_output(['curl', '-fsSL', url], timeout=30)
    record = dict(question='Q29.1', method='M29.1', utc=datetime.now(timezone.utc).isoformat(),
                  python=platform.python_version(), system=platform.platform(), url=url,
                  recorder=sha256(HERE.read_bytes()).hexdigest(), **extract(raw, build))
    with open(sys.argv[1], 'x') as out:
        print(json.dumps(record, indent=2), file=out)
