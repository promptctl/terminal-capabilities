"""M11.2. A private tmux client terminates here. No output is forwarded to a terminal."""
import base64
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import pty
import re
import secrets
import select
import struct
import subprocess as sp
import sys
import tempfile
import termios
import time


def writer():
    print('READY', flush=True)
    for line in sys.stdin:
        raw = b'\x1b]52;c;' + base64.b64encode(os.environ['SAMPLE'].encode()) + b'\x07'
        if line.strip() == 'wrap':
            raw = b'\x1bPtmux;' + raw.replace(b'\x1b',b'\x1b\x1b') + b'\x1b\\'
        os.write(1, raw + b'\r\nWRITTEN\r\n')


def exercise(policy, ms, wrap, origin, grant):
    sample = secrets.token_hex(8)
    row = dict(policy=policy, ms=ms, wrap=wrap, origin=origin, grant=grant, length=len(sample))
    with tempfile.TemporaryDirectory() as base:
        socket = Path(base)/'socket'
        env = dict(HOME=base, PATH=os.environ['PATH'], TERM='xterm-256color', SAMPLE=sample, LANG='C')
        cfg = Path(base)/'tmux.conf'
        cfg.write_text('set -g status off\nset -s set-clipboard ' + policy +
                       '\nset -g allow-passthrough ' + ('on' if wrap == 'on' else 'off') +
                       '\nset -as terminal-overrides ' + ("',*:Ms=\\E]52;%p1%s;%p2%s\\007'" if ms else "',*:Ms@'") + '\n')
        args = ['tmux', '-S', str(socket), '-f', str(cfg)]

        def call(*options, check=True):
            return sp.run([*args,*options], env=env, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.PIPE,
                          timeout=3, check=check)

        def drain(interval, marker=None):
            data = bytearray()
            end = time.monotonic() + interval
            while time.monotonic() < end:
                if not select.select([master], [], [], max(0,end-time.monotonic()))[0]:
                    break
                chunk = os.read(master, 65536)
                if not chunk:
                    break
                data.extend(chunk)
                if marker and marker in data:
                    break
            return bytes(data)

        call('new-session','-d','-s','study','-x','80','-y','24',sys.executable,'-I',str(Path(__file__).resolve()),'child')
        pid, master = pty.fork()
        if pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH',24,80,0,0))
            os.execvpe('tmux',args+['attach-session','-t','study'],env)
        try:
            row['ready'] = b'READY' in drain(2, b'READY')
            client, = call('list-clients','-F','#{client_name}').stdout.decode().splitlines()
            row['setting'] = call('show','-sv','set-clipboard').stdout.decode().strip()
            row['passing'] = call('show','-gv','allow-passthrough').stdout.decode().strip()
            info = call('show-messages','-T','-t',client).stdout.decode()
            row['cap'] = [s.strip() for s in info.splitlines() if re.search(r'\bMs\b',s)]
            row['empty'] = not call('list-buffers').stdout
            before = drain(.06)
            row['initial_frames'] = before.count(b'\x1b]52;')
            start = time.monotonic_ns()
            if origin == 'tmux':
                call('set-buffer','-w','-t',client,sample)
                call('display-message','-p','#{pane_id}')
            else:
                call('send-keys','-t','study','wrap' if wrap else 'plain','Enter')
            data = drain(.2)
            row['ns'] = time.monotonic_ns() - start
            row['control'] = b'WRITTEN' in data if origin == 'app' else call('list-clients').returncode == 0
            row['buffer'] = call('save-buffer','-',check=False).stdout == sample.encode()
            frames = re.findall(rb'\x1b\]52;([^;]*);([A-Za-z0-9+/=]*)(?:\x07|\x1b\\)',data)
            row['count'] = data.count(b'\x1b]52;')
            row['targets'] = [selection.decode() for selection, _ in frames]
            provider = None
            for _, encoded in frames:
                if grant:
                    provider = base64.b64decode(encoded,validate=True)
            row['changed'] = provider == sample.encode()
            provider = None
            if call('list-buffers').stdout:
                call('delete-buffer')
            row['cleared'] = not call('list-buffers').stdout and provider is None
        finally:
            call('kill-session','-t','study',check=False)
            os.close(master)
            os.waitpid(pid,0)
            row['gone'] = call('has-session','-t','study',check=False).returncode != 0
    row['removed'] = not Path(base).exists()
    return row


if __name__ == '__main__':
    if sys.argv[1:] == ['child']:
        writer()
    else:
        run = dict(question='Q11.1',method='M11.2',utc=time.strftime('%FT%TZ',time.gmtime()),system=platform.system(),
                   release=platform.release(),python=platform.python_version(),
                   tmux=sp.check_output(['tmux','-V']).decode().strip(),
                   recorder=sha256(Path(__file__).read_bytes()).hexdigest(), trials=[])
        try:
            for mode in ('on','external','off'):
                for enabled in (True,False):
                    for source in ('app','tmux'):
                        run['trials'].append(exercise(mode,enabled,None,source,True))
            for path in ('off','on'):
                for allowed in (False,True):
                    run['trials'].append(exercise('off',False,path,'app',allowed))
        finally:
            print(json.dumps(run, indent=2))
