"""A private M02.1 writer and an independent, fresh browser surface per frame."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from display.capture import frame

HOSTS = ('direct', 'tmux', 'styled', 'screen')
WIDGET = ROOT/'display/stripe.mjs'


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def client():
    if 'TMUX' not in os.environ:
        return None
    return subprocess.check_output(['tmux', 'display-message', '-p',
        '#{client_termname}|#{window_active}|#{pane_active}|#{client_termfeatures}'],
        text=True, timeout=2).strip()


def emit(path):
    signal.alarm(8)
    start = time.monotonic_ns()
    data = bytes.fromhex((path/'frame').read_text())
    before = client()
    initial = list(os.get_terminal_size(1))
    sent = os.write(1, data)
    if sent != len(data):
        raise OSError('short write')
    while not (path/'painted').exists():
        time.sleep(.01)
    record = dict(sent=sent, before=before, after=client(), grid=initial,
                  final=list(os.get_terminal_size(1)), elapsed_ns=time.monotonic_ns()-start)
    (path/'receipt').write_text(json.dumps(record))
    (path/'complete').write_text(os.environ['TERM'])


# [LAW:effects-at-boundaries] Receiver inventory is read inside the isolated pane, independent of its launcher.
def send(host, data, links):
    with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
        path = Path(tmp)
        (path/'frame').write_text(data)
        command = []
        if host in ('tmux', 'styled'):
            (path/'rc').write_text('set -g status off\nset -g set-titles off\n')
            flags = (['hyperlinks'] if links else []) + (['usstyle'] if host == 'styled' else [])
            command = ['tmux', '-S', str(path/'s'), '-f', str(path/'rc')]
            if flags:
                command.extend(['-T', ','.join(flags)])
            command.append('new-session')
        elif host == 'screen':
            command = ['screen', '-m', '-S', path.name, '-c', '/dev/null']
        elif host != 'direct':
            raise ValueError('unexpected path')
        received = frame(path, command + [sys.executable, '-IB', str(HERE), '--emit', str(path)])
        writer = json.loads((path/'receipt').read_bytes())
    return dict(host=host, emitted=data, writer=writer, **received, removed=not path.exists())


def environment():
    entry = subprocess.check_output(['infocmp', '-x', 'xterm-256color'], timeout=3)
    return dict(utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                system=platform.platform(), tmux=subprocess.check_output(['tmux', '-V'], text=True).strip(),
                screen=subprocess.run(['screen', '-v'], capture_output=True, text=True).stdout.strip(),
                description=sha256(b'\n'.join(line for line in entry.splitlines() if not line.startswith(b'#'))).hexdigest(),
                instruments={str(p.relative_to(ROOT)): digest(p) for p in
                             [HERE, ROOT/'display/capture.py', WIDGET, ROOT/'display/package-lock.json']},
                binaries={tool: digest(shutil.which(tool)) for tool in ['screen', 'tmux']})


def observe(data, cases, node='node'):
    data['rows'] = []
    for case in cases:
        data['rows'].append({**send(case['host'], case['emitted'], data.get('links', True)), **case})
    result = subprocess.run([node, WIDGET], text=True, check=True, timeout=60, capture_output=True,
                            input=json.dumps([r['frame_hex'] for r in data['rows']]))
    data['observer'] = json.loads(result.stdout)
    data['observer_exit'] = result.returncode


def save(path, data, cases, node='node'):
    start = time.monotonic_ns()
    with open(path, 'x') as output:
        try:
            observe(data, cases, node)
        except Exception as error:
            data['failure'] = type(error).__name__
            raise
        finally:
            data['elapsed_ns'] = time.monotonic_ns()-start
            print(json.dumps(data, separators=(',', ':')), file=output)


def shapes():
    for host in HOSTS:
        for name, styles in [('plain', ('',)*3), ('single', ('4',)*3), ('requested', ('4', '4:2', '4:3'))]:
            frame = 'P'+''.join('['+(f'\x1b[{style}mWW\x1b[24m' if style else 'WW')+']' for style in styles)+'END'
            yield dict(host=host, name=name, emitted=frame.encode().hex())


if __name__ == '__main__':
    if sys.argv[1] == '--emit':
        emit(Path(sys.argv[2]))
    else:
        links = '--no-links' not in sys.argv
        save(sys.argv[1], dict(question='Q03.1', method='M03.3' if links else 'M03.3b',
                               links=links, **environment()), shapes())
