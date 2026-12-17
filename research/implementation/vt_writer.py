"""M13.9. Replay Windows measurements into two independently received installed CLI streams."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
OLD = ROOT.parent/'.lit/ci/terminal-capabilities-0.23.0.tgz'
ENV = dict(TERM='xterm-256color', COLORTERM='truecolor')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def treatments():
    console = json.loads((ROOT/'foundations/windows/E24.json').read_bytes())
    pair = json.loads((ROOT/'evidence/E48b.json').read_bytes())
    masks = next(item['child'] for item in pair['cases'] if item['case'] == 'conemu-native')

    def writer(flags):
        return dict(mode=dict(status='read', flags=flags))

    def row(name, stdin, left, right):
        return dict(name=name, input=stdin, outputs=[left, right])

    for phase in ['before', 'active', 'after']:
        mask = masks[phase]
        yield row(phase, mask['input'], writer(mask['output']), writer(mask['error']))
    pipe = console['redirected_pipes']['child']['console_api_handles']['stdout']
    bridge = console['conpty']['child']
    yield row('error', 503, dict(transport='pipe', mode=dict(status='failed', error=pipe['error_code'])),
              dict(transport='conpty', mode=dict(status='failed', error=bridge['handles']['stderr']['error_code'])))
    device = bridge['console_device_handles']['CONOUT$']['mode']
    yield row('device', 503, dict(transport='conpty', **writer(device['mode_flags'])), {})
    yield row('split', 512, writer(7), writer(3))
    yield row('swap', 512, writer(3), writer(7))
    yield row('echo', 4, writer(4), writer(5))
    yield row('direction', 512, writer(513), writer(1))
    yield row('missing', 4, dict(mode=dict(status='invalid')), dict(mode=dict(status='unavailable')))
    yield row('redirect', 0, dict(transport='pipe', **writer(7)), dict(transport='file', **writer(7)))


def collect(node, version, archive, package):
    start = time.monotonic_ns()
    record = dict(question='Q13.1', method='M13.9', node=version, package=package, sha256=archive,
                  recorder=digest(HERE), caller=digest(Path('vt_writer.mjs')), previous=digest(OLD),
                  system=platform.platform(), python=platform.python_version(), utc=datetime.now(timezone.utc).isoformat(),
                  env=ENV, trials=list(treatments()))
    if record['previous'] != 'a67a3607df49fe5f992c2f52bbb4f50ed4f1eca8caedfda893fa3839c403a094':
        raise ValueError('expected public 0.23.0 archive')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        subprocess.run(['tar', '-xzf', OLD, '-C', root], timeout=5, check=True)
        args = dict(previous=(root/'package/dist/index.js').as_uri(), trials=record['trials'])
        child = subprocess.run([node, 'vt_writer.mjs'], env=ENV, input=json.dumps(args).encode(), timeout=10,
                               capture_output=True, check=True)
        record.update(json.loads(Path('result.json').read_bytes()), exit=child.returncode,
                      streams=[child.stdout.hex(), child.stderr.hex()])
    record.update(removed=not root.exists(), elapsed_ns=time.monotonic_ns()-start)
    return record


if __name__ == '__main__':
    data = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as out:
        print(json.dumps(data, indent=1), file=out)
