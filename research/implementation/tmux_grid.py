"""M02.3. Send both representations independently of any detector."""
from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from clients import Client, collect, running, wait_for_exit

PANE = ROOT/'clients.py'
GRID = ROOT/'foundations/transport/grid.mjs'
TERM = 'xterm-256color'
LABEL = b'[\033]8;id=sample;https://synthetic.invalid/id\033\\there\033]8;;\033\\]END'
OPAQUE = b'\033[3;1H'+LABEL
FRAME = (b'\033[1;1H'+LABEL+b'\033[5;1HREADY'+b'\033Ptmux;'+OPAQUE.replace(b'\033', b'\033\033')+
         b'\033\\\033[7;1HFINISH')


def run(binary, request, setting):
    start = time.monotonic_ns()
    with tempfile.TemporaryDirectory(dir='/tmp') as private, ExitStack() as stack:
        root = Path(private)
        env = dict(PATH=os.environ['PATH'], HOME=private, TERM=TERM, SHELL='/bin/sh',
                   LANG='C', TERMINFO='/usr/share/terminfo')
        conf = f'set -g status off\nset -g set-titles off\nset -g default-terminal {TERM}\nset -g allow-passthrough {setting}\n'
        (root/'rc').write_text(conf)
        base = [str(binary), '-S', str(root/'s'), '-f', str(root/'rc')]

        def tmux(*args):
            return subprocess.check_output([*base, *args], text=True, env=env, timeout=5).strip()

        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(root/'p'))
        listener.listen(1)
        listener.settimeout(5)
        tmux('new-session', '-d', '-x', '80', '-y', '24', '-s', 'lab',
             sys.executable, '-IB', str(PANE), '--pane', str(root/'p'))
        server = None

        def cleanup():
            if server is None or running(server):
                tmux('kill-session', '-t', 'lab')
                if server is not None:
                    wait_for_exit(server)
        stack.callback(cleanup)
        server = int(tmux('display-message', '-p', '#{pid}'))
        flags = ['-T', request] if request else []
        client = Client(stack, [*base, *flags, 'attach-session', '-t', 'lab'], env)
        channel = stack.enter_context(listener.accept()[0])
        channel.settimeout(5)
        stream = stack.enter_context(channel.makefile('rb'))
        pane = json.loads(stream.readline())

        def inventory():
            deadline = time.monotonic()+4
            while time.monotonic() < deadline:
                report = tmux('list-clients', '-F',
                              '#{client_pid}|#{client_termname}|#{client_width}|#{client_height}|#{client_termfeatures}')
                if report:
                    pid, report = report.split('|', 1)
                    if int(pid) != client.process.pid:
                        raise RuntimeError('unexpected client')
                    return dict(client=report, option=tmux('show-options', '-gv', 'allow-passthrough'),
                                visible=tmux('display-message', '-p', '#{window_active}|#{pane_active}'))
                time.sleep(.01)
            raise TimeoutError('client absent')

        before = inventory()
        startup = collect(client.fd)
        channel.sendall(FRAME.hex().encode()+b'\n')
        ack = json.loads(stream.readline())
        observed = collect(client.fd, b'FINISH')
        after = inventory()
        tmux('detach-client', '-t', os.ttyname(client.slave))
        teardown = client.finish()
        channel.sendall(b'stop\n')
        restored = json.loads(stream.readline())
        wait_for_exit(server)
        description = subprocess.check_output(['infocmp', '-x', TERM], env=env, timeout=5)
    data = dict(hex=startup['hex']+observed['hex'], inspectGrid=True)
    parser = subprocess.check_output(['node', GRID], text=True, input=json.dumps(data)+'\n', timeout=5)
    return dict(request=request, setting=setting, config=conf, before=before, pane=pane, ack=ack,
                startup=startup, observed=observed, after=after, parser=json.loads(parser),
                teardown=teardown, writer=restored, server_exited=not running(server),
                description_sha256=sha256(description).hexdigest(), elapsed_ns=time.monotonic_ns()-start)


def main(destination):
    binary = Path(shutil.which('tmux')).resolve()
    record = dict(question='Q02.1', method='M02.3', utc=datetime.now(timezone.utc).isoformat(),
                  system=platform.platform(), python=platform.python_version(),
                  node=subprocess.check_output(['node', '-v'], text=True).strip(),
                  version=subprocess.check_output([binary, '-V'], text=True).strip(),
                  binary=sha256(binary.read_bytes()).hexdigest(), frame=FRAME.hex(),
                  instruments={str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
                               for p in (HERE, PANE, GRID, ROOT/'display/package-lock.json')}, rows=[])
    with open(destination, 'x') as output:
        try:
            for request in ['', 'hyperlinks']:
                for setting in ['off', 'on']:
                    record['rows'].append(run(binary, request, setting))
        except BaseException as error:
            record['failure'] = type(error).__name__
            raise
        finally:
            print(json.dumps(record, indent=2), file=output)


if __name__ == '__main__':
    main(sys.argv[1])
