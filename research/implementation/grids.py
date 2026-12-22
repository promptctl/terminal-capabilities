"""M16.5. Compare the installed caller with two independent kernel grids and the M16.4b host observations."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import select
import subprocess
import sys
import termios
import time

node, version, archive, package, output = sys.argv[1:]
source = Path(__file__).resolve()
host = source.parents[1] / 'evidence/E58b.json'


def grid(size):
    return dict(columns=size[0], rows=size[1])


frames = [dict(widget=grid(s['widget']['grid']), backend=grid(s['sent']['writer']))
          for s in json.loads(host.read_bytes())['steps']]


def observe(pipe):
    start = time.monotonic_ns()
    pair = [os.openpty(), os.openpty()]
    result = Path('grids.json')
    try:
        for (_, slave), size in zip(pair, [(19, 71), (14, 53)]):
            termios.tcsetwinsize(slave, size)
        before = [termios.tcgetattr(s) for _, s in pair]
        run = subprocess.run([node, 'grids.mjs', result, json.dumps(frames)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE if pipe else pair[0][1], stderr=pair[1][1], timeout=10)
        sizes = [list(reversed(termios.tcgetwinsize(m))) for m, _ in pair]
        wire = [(os.read(m, 8192) if select.select([m], [], [], 0)[0] else b'').hex() for m, _ in pair]
        flags = before == [termios.tcgetattr(s) for _, s in pair]
    finally:
        for m, s in pair:
            os.close(m)
            os.close(s)
    return dict(pipe=pipe, sizes=sizes, result=json.loads(result.read_bytes()) if not run.returncode else None,
                wire=wire, stdout=(run.stdout or b'').hex(), exit=run.returncode, unchanged=flags,
                start=start, closed=time.monotonic_ns())


with Path(output).open('x') as out:
    json.dump(dict(questions=['Q16.1', 'Q16.2'], method='M16.5', utc=datetime.now(timezone.utc).isoformat(),
                   system=platform.platform(), node=version, archive=archive, package=package,
                   digests={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (source, host, Path('grids.mjs'))},
                   runs=[observe(False), observe(True)]), out, indent=2)
