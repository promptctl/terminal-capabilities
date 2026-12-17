"""M04.4. Compare two descriptor-specific recommendations at separate raw PTY masters."""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import pty
import select
import subprocess
import sys
import tempfile
import time
import tty

HERE = Path(__file__).resolve()
BASE = HERE.parents[2]/'.lit/ci/terminal-capabilities-0.21.0.tgz'
TERM = 'pctlcolour'
SOURCE = f'{TERM}|controlled colour comparison,\n\tcolors#256,\n\tTc,\n'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def treatments(entry):
    def writer(*bits, values=None, **options):
        if values is not None:
            options['terminfo'] = dict(entry, values=values)
        return dict(bits=bits, **options)

    def pair(name, left, right, **flags):
        return dict(name=name, env=dict(TERM=TERM, **flags), writers=[left, right])

    yield pair('database', writer(terminfo=entry), writer(values={'colors': 256}))
    yield pair('unmatched', writer(terminfo=dict(entry, term='old')), writer(terminfo=dict(
        term=TERM, status='missing', origin='fixture')))
    yield pair('counts', writer(values={'colors': 16777216}), writer(values={'colors': 8}))
    yield pair('corrected', writer(terminfo=dict(entry, corrections={'Tc': False})), writer(values={'RGB': True}))
    yield pair('channels', writer(values={'RGB': '8/8/8'}), writer(values={'RGB': '5/6/5'}))
    yield pair('templates', writer(values={'setrgbf': 'fg', 'setrgbb': 'bg'}), writer(values={'setrgbf': 'fg'}))
    yield pair('reports', writer(24), writer(4))
    yield pair('reverse', writer(4), writer(24))
    yield pair('stale', writer(24, stale=True), writer(1))
    yield pair('conflict', writer(24, 8), writer(4, terminfo=entry))
    yield pair('recipient', writer(24, detached=True), writer(24))
    yield pair('malformed', writer(values={'RGB': '8/8/8x'}), writer(values={'RGB': 8}))
    for key, value in [('CI', '1'), ('CI', '0'), ('NO_COLOR', '0'), ('FORCE_COLOR', '0'),
                       ('FORCE_COLOR', ''), ('FORCE_COLOR', '3')]:
        yield pair(key+'='+value, writer(24), writer(4), **{key: value})


def collect(node, version, package_hash, package):
    start = time.monotonic_ns()
    caller = Path('depth.mjs')
    record = dict(question='Q04.1', method='M04.4', utc=datetime.now(timezone.utc).isoformat(),
                  package=package, sha256=package_hash, baseline=digest(BASE), node=version,
                  system=platform.platform(), python=platform.python_version(), recorder=digest(HERE),
                  caller=digest(caller), source=SOURCE, tools={cmd: subprocess.check_output(
                      [cmd, '-V'], text=True).strip() for cmd in ['tic', 'infocmp']})
    if record['baseline'] != '1a58b87fd8eb45a643647242403869d6895a10bad0b99969af927d8559b8d9f7':
        raise ValueError('expected public 0.21.0')
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        root = Path(folder)
        subprocess.run(['tar', '-xzf', BASE, '-C', root], check=True, timeout=5)
        source = root/'entry'
        source.write_text(SOURCE)
        subprocess.run(['tic', '-x', '-o', root, source], timeout=5, check=True)
        raw = subprocess.check_output(['infocmp', '-A', root, '-1', '-x', TERM], timeout=5, text=True)
        fields = [line.strip() for line in raw.splitlines() if not line.startswith('#')]
        record['description'] = fields
        entry = dict(term=TERM, status='found', origin='private', values=dict(
            colors=int(next(v for v in fields if v.startswith('colors#'))[7:-1], 0), Tc='Tc,' in fields))
        record['trials'] = list(treatments(entry))
        # [LAW:effects-at-boundaries] Acquire and register one disposable pair at a time.
        pairs = []
        for _ in range(2):
            master, slave = pty.openpty()
            pairs.append((master, slave))
            stack.callback(os.close, master)
            stack.callback(os.close, slave)
            tty.setraw(slave)
        stimulus = dict(trials=record['trials'], entry=entry, previous=(root/'package/dist/index.js').as_uri())
        result = subprocess.run([node, caller], input=json.dumps(stimulus).encode(),
                                stdout=pairs[0][1], stderr=pairs[1][1], env={'TERM': TERM},
                                timeout=10)
        record['streams'] = []
        for master, _ in pairs:
            raw = bytearray()
            # [LAW:no-silent-failure] The child has exited. Reject overflow rather than retaining a prefix.
            while select.select([master], [], [], 0.1)[0]:
                raw.extend(os.read(master, 4096))
                if len(raw) > 8192:
                    raise ValueError('unexpected PTY volume')
            record['streams'].append(raw.hex())
        if result.returncode:
            raise RuntimeError(bytes.fromhex(record['streams'][1]).decode(errors='replace'))
        record.update(json.loads(Path('result.json').read_bytes()), exit=result.returncode)
    record.update(removed=not root.exists(), elapsed_ns=time.monotonic_ns()-start)
    return record


if __name__ == '__main__':
    payload = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as out:
        print(json.dumps(payload, indent=2), file=out)
