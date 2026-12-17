"""M13.10b. Attach an independent receiver to each installed writer."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import select
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import ROOT, digest

HERE = Path(__file__).resolve()
BROWSER = HERE.with_name('widget.mjs')
WSL = ROOT/'foundations/wsl/E25.json'


def trial(node, name, replay=None):
    r, w = os.openpty() if name == 'pty' else os.pipe()
    env = dict(TERM='xterm-256color')
    if name == 'record':
        env['FORCE_COLOR'] = '2'
    with os.fdopen(r, 'rb') as source, os.fdopen(w, 'wb') as writer:
        run = subprocess.run([node, 'adapters.mjs'], stdout=writer, stderr=subprocess.PIPE, env=env,
                             input=json.dumps(dict(name=name, replay=replay)).encode(), timeout=10, check=True)
        data = json.loads(Path('result.json').read_bytes())
        frame = bytearray()
        while select.select([source], [], [], 0)[0]:
            frame.extend(os.read(r, 4096))
        data.update(env=env, tty=os.isatty(w), exit=run.returncode, error=run.stderr.hex(), frame=frame.hex())
    return dict(**data, closed=source.closed and writer.closed)


def collect(node, version, archive, package):
    start = time.monotonic_ns()
    data = dict(question='Q13.1', method='M13.10b', node=version, package=package, sha256=archive,
                recorder=digest(HERE), caller=digest(Path('adapters.mjs')), wsl=digest(WSL),
                system=platform.platform(), python=platform.python_version(), utc=datetime.now(timezone.utc).isoformat())
    guest = json.loads(WSL.read_bytes())
    rows = [trial(node, name) for name in ('pty', 'pipe', 'relay', 'strip', 'record')]
    for name, host in [('terminal', guest['frontend_attempts']['windows_terminal']),
                       ('redirect', guest['process_stream_control'])]:
        rows.append(trial(node, name, dict(transport='wsl', isTTY=host['probe']['fds']['1']['isatty'])))
    rows.append(trial(node, 'withheld', dict(transport='wsl')))
    frames = [row['frame'] for row in rows[1:4]]
    browser = subprocess.run([node, BROWSER], input=json.dumps(frames).encode(), timeout=60,
                             stdout=subprocess.PIPE, check=True)
    data.update(rows=rows, browser=json.loads(browser.stdout), exit=browser.returncode,
                elapsed_ns=time.monotonic_ns()-start, removed=all(row['closed'] for row in rows))
    return data


if __name__ == '__main__':
    evidence = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as out:
        print(json.dumps(evidence, indent=1), file=out)
