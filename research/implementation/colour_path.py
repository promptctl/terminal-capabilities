"""M30.4. Collect caller, intermediary and recipient observations separately."""
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time

HERE = Path(__file__).resolve()
OBSERVER = HERE.parents[1]/'display/colour-path.mjs'
LESS = '/usr/bin/less'
RGB = b'P\x1b[38;2;94;135;175mR\x1b[38;2;96;135;175mT\x1b[0m.END\n'
STRIP = """import {stripVTControlCharacters} from 'node:util'
import {readFileSync} from 'node:fs'
process.stdout.write(stripVTControlCharacters(readFileSync(0, 'utf8')))"""


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def quantize(raw):
    # The E54 transform uses a nearest-neighbour lookup, independent of the caller's thresholds.
    levels = (0, 95, 135, 175, 215, 255)

    def channel(value):
        return min(range(6), key=lambda i: abs(levels[i]-int(value)))

    def index(match):
        red, green, blue = map(channel, match.groups())
        return f'\033[38;5;{16+36*red+6*green+blue}m'.encode()

    return re.sub(rb'\x1b\[38;2;(\d+);(\d+);(\d+)m', index, raw)


def own_session(options):
    fcntl.ioctl(1, termios.TIOCSCTTY, 0)
    before = termios.tcgetattr(1)
    child = subprocess.run([LESS, *options], stderr=subprocess.PIPE, timeout=5)
    after = termios.tcgetattr(1)
    pending, = struct.unpack('i', fcntl.ioctl(1, termios.FIONREAD, bytes(4)))
    report = dict(options=options, grid=termios.tcgetwinsize(1), restored=before == termios.tcgetattr(1),
                  pending=pending,
                  changes=[[i, str(x), str(y)] for i,(x,y) in enumerate(zip(before,after)) if x != y],
                  exit=child.returncode, errors=child.stderr.hex())
    print(json.dumps(report), file=sys.stderr)


def display(raw, options, home):
    with ExitStack() as stack:
        master, slave = pty.openpty()
        stack.callback(os.close, master)
        stack.callback(os.close, slave)
        termios.tcsetwinsize(slave, (24, 80))
        start = time.monotonic_ns()
        # [LAW:no-ambient-temporal-coupling] Drain before waiting for terminal teardown.
        owner = subprocess.Popen([sys.executable, '-IB', HERE, '--pager', *options],
                                 stdin=subprocess.PIPE, stdout=slave, stderr=subprocess.PIPE,
                                 env=dict(HOME=home, TERM='xterm-256color', LESSHISTFILE='-', LC_ALL='C'),
                                 start_new_session=True)
        data = bytearray()
        try:
            owner.stdin.write(raw)
            owner.stdin.close()
            while True:
                if time.monotonic_ns()-start > 10_000_000_000 or len(data) > 8192:
                    raise ValueError('pager timeout or overflow')
                # After the last writer exits, one final readiness check includes its final write.
                exited = owner.poll() is not None
                if select.select([master], [], [], 0 if exited else 0.05)[0]:
                    part = os.read(master, 4096)
                    if not part:
                        break
                    data.extend(part)
                elif exited:
                    break
            if owner.wait(timeout=1):
                raise RuntimeError(owner.stderr.read().decode())
            return dict(json.loads(owner.stderr.read()), ns=time.monotonic_ns()-start, output=data.hex())
        finally:
            if owner.poll() is None:
                owner.kill()
            owner.wait(timeout=2)
            owner.stderr.close()
            owner.stdin.close()


def run(node, home, name, mode):
    options = ['-FX' if name == 'quoted' else '-FRX']
    pager = dict(kind='less', version='668', output='tty', options='unknown' if name == 'missing' else options)
    hops = [dict(kind='quantize', palette='xterm-256')] if name == 'cube' else []
    shared = name == 'shared'
    env = dict(TERM='xterm-256color', COLORTERM='truecolor')
    if name in ('split', 'shared'):
        env['FORCE_COLOR'] = '3'
    stimulus = dict(mode=mode, formatter=dict(colour='strip' if name == 'strip' else 'preserve'),
                    hops=hops+[pager], overlap='machine' if shared else 'separate')
    row = dict(name=name, mode=mode, env=env, stimulus=stimulus)
    if mode == 'control':
        raw = RGB
    else:
        Path('result.json').unlink(missing_ok=True)
        result = subprocess.run([node, 'colour_path.mjs'], input=json.dumps(stimulus).encode(),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT if shared else subprocess.PIPE,
                                env=env, timeout=5, check=True)
        row.update(report=json.loads(Path('result.json').read_bytes()), exit=result.returncode,
                   machine=result.stdout.hex(), merged=shared)
        raw = result.stderr or b''
    row['producer'] = raw.hex()
    if not shared:
        if stimulus['formatter']['colour'] == 'strip':
            raw = subprocess.check_output([node, '--input-type=module', '-e', STRIP], input=raw, timeout=5)
        row['formatted'] = raw.hex()
        if hops:
            raw = quantize(raw)
        row.update(converted=raw.hex(), pager=display(raw, options, home))
    return row


def collect(node, version, archive, package):
    start = time.monotonic_ns()
    record = dict(question='Q30.1', method='M30.4', package=package, sha256=archive,
                  utc=datetime.now(timezone.utc).isoformat(), system=platform.platform(),
                  node=version, python=platform.python_version(), recorder=digest(HERE),
                  caller=digest('colour_path.mjs'), observer=digest(OBSERVER),
                  lock=digest(OBSERVER.with_name('package-lock.json')),
                  less=subprocess.check_output([LESS, '--version'], text=True, timeout=5).splitlines()[0])
    with tempfile.TemporaryDirectory() as home:
        rows = []
        for name in ['preserve', 'quoted', 'strip', 'cube', 'missing', 'split', 'shared']:
            if name in ('preserve', 'quoted', 'strip', 'cube'):
                rows.append(run(node, home, name, 'control'))
            for mode in ('incumbent', 'bare', 'complete'):
                rows.append(run(node, home, name, mode))
        frames = [row['pager']['output'] for row in rows if 'pager' in row]
        observed = subprocess.run([node, OBSERVER], text=True, input=json.dumps(frames), timeout=10,
                                  stdout=subprocess.PIPE, check=True)
        record.update(rows=rows, display=json.loads(observed.stdout), exit=observed.returncode)
    record.update(removed=not Path(home).exists(), elapsed_ns=time.monotonic_ns()-start)
    return record


if __name__ == '__main__':
    if sys.argv[1] == '--pager':
        own_session(sys.argv[2:])
        sys.exit(0)
    payload = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as out:
        print(json.dumps(payload, indent=2), file=out)
