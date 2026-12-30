"""M05.3b. Exercise real private relays without importing the detection library."""
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import termios
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(ROOT)]
from audience import finish_screen, GRID
from clients import Client, collect, send
from handoff import configured

PANE = ROOT/'clients.py'
TERM = 'xterm-256color'
ESC, ST = b'\033', b'\033\\'
URI = b'https://example.org/study'
SCREEN = 'startup_message off\nvbell off\n'


def seat(command):
    # [LAW:effects-at-boundaries] Keep the private session leader alive for the final termios check.
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    before = termios.tcgetattr(0)
    result = subprocess.run(command, cwd=os.environ['HOME'], timeout=35)
    after = termios.tcgetattr(0)
    termios.tcsetattr(0, termios.TCSANOW, before)
    Path(os.environ['HOME'], 'teardown').write_text(json.dumps(dict(
        exit=result.returncode, changed=[i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]],
        lflag_delta=before[3] ^ after[3], restored=configured(termios.tcgetattr(0)) == configured(before))))
    result.check_returncode()


def envelope(body, hops):
    for hop in reversed(hops):
        if hop == 'tmux':
            body = b'tmux;' + body.replace(ESC, ESC*2)
        body = ESC + b'P' + body + ST
    return body


def frame(name, path):
    if name == 'forward':
        return envelope(b'\033[7;13H\033[6n', path)
    end = b'\007' if name == 'bel' else ST
    label = b'\033[1;1H[\033]8;;' + URI + end + b'there\033]8;;' + end + b']END'
    if name == 'native':
        return label + b'\033[3;7H\033[6n'
    return envelope(label, path)


def observe(hops, setting, name):
    start = time.monotonic_ns()
    with tempfile.TemporaryDirectory(dir='/tmp') as folder, ExitStack() as stack:
        root = Path(folder)
        env = dict(TERM=TERM, HOME=folder, SHELL='/bin/sh', PATH=os.environ['PATH'], LANG='C',
                   SCREENDIR=str(root/'screens'))
        (root/'screens').mkdir(mode=0o700)
        rc = f'set -g status off\nset -g set-titles off\nset -g allow-passthrough {setting}\n'
        (root/'tmuxrc').write_text(rc)
        (root/'screenrc').write_text(SCREEN)
        base = ['tmux', '-S', str(root/'s'), '-f', str(root/'tmuxrc')]
        screen = ['screen', '-m', '-c', str(root/'screenrc'), '-S', 'lab']

        def mux(*args):
            return subprocess.check_output([*base, *args], timeout=4, text=True, env=env).strip()

        def inventory():
            if 'tmux' not in hops:
                return None
            return dict(client=mux('list-clients', '-F', '#{client_termname}|#{client_termfeatures}'),
                        active=mux('display-message', '-p', '#{window_active}|#{pane_active}'),
                        gate=mux('show-options', '-gv', 'allow-passthrough'))

        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(root/'p'))
        listener.listen(1)
        command = [sys.executable, '-IB', str(PANE), '--pane', str(root/'p')]
        for hop in hops:
            command = ([*base, '-T', 'hyperlinks', 'new-session', '-s', 'lab'] if hop == 'tmux' else screen) + command
        # [LAW:effects-at-boundaries] Both servers use only this attempt's socket directory.
        def cleanup():
            if (root/'s').exists():
                subprocess.run([*base, 'kill-session', '-t', 'lab'], env=env, capture_output=True, timeout=3)
            if list((root/'screens').glob('*.lab')):
                subprocess.run(['screen', '-S', 'lab', '-X', 'quit'], env=env, capture_output=True, timeout=3)
        stack.callback(cleanup)
        client = Client(stack, [sys.executable, '-IB', str(HERE), '--seat', *command], env)
        startup = bytearray()
        deadline = time.monotonic()+5
        while True:
            ready = select.select([listener, client.fd], [], [], max(0,deadline-time.monotonic()))[0]
            if listener in ready:
                break
            if not ready or time.monotonic() >= deadline:
                raise TimeoutError('No pane readiness')
            startup.extend(os.read(client.fd,8192))
        channel = stack.enter_context(listener.accept()[0])
        channel.settimeout(4)
        stream = stack.enter_context(channel.makefile('rb'))
        pane = json.loads(stream.readline())
        def ask(value):
            channel.sendall(value.encode() + b'\n')
            return json.loads(stream.readline())

        parser = stack.enter_context(subprocess.Popen(['node', GRID], text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE))
        def inspect(data):
            print(json.dumps(dict(hex=data, inspectGrid=True)), file=parser.stdin, flush=True)
            if not select.select([parser.stdout], [], [], 4)[0]:
                raise TimeoutError('No grid')
            return json.loads(parser.stdout.readline())

        initial = startup.hex() + collect(client.fd)['hex']
        discovery = inspect(initial)
        before = inventory()
        def sample():
            # Clear both sides before each arm. Wait for a distinct outer marker before the candidate.
            marker = b'CONTROL'
            control = ask((b'\033[2J\033[10;1H'+marker).hex())
            barrier = collect(client.fd, marker)
            control_grid = inspect(barrier['hex'])
            sent = ask(frame(name,hops).hex())
            outer = collect(client.fd)
            seen = inspect(outer['hex'])
            early = ask('read')
            # [LAW:verifiable-goals] An observed reply predating this release cannot come from this parser.
            for reply in seen['replies']:
                send(client.fd, bytes.fromhex(reply))
            later = ask('read')
            return dict(name=name, control=control, barrier=barrier, reset=control_grid, sent=sent,
                                outer=outer, seen=seen, early=early, later=later)
        result = sample()
        after = inventory()
        restored = ask('stop')
        teardown = finish_screen(client,root)
        parser.stdin.close()
        parser_exit = parser.wait(timeout=3)
        gone = 'tmux' not in hops or subprocess.run([*base,'has-session','-t','lab'],env=env,
                                                   capture_output=True,timeout=4).returncode != 0
        closed = not list((root/'screens').glob('*.lab'))
    return dict(path=hops, tmuxrc=rc, screenrc=SCREEN, before=before, after=after, pane=pane,
                startup=initial, discovery=discovery, sample=result, restored=restored, teardown=teardown,
                parser_exit=parser_exit, tmux_closed=gone, screen_closed=closed, elapsed_ns=time.monotonic_ns()-start)


def main(output):
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    def version(*args):
        return subprocess.run(args, text=True, capture_output=True, timeout=3).stdout.strip()
    study = dict(question='Q05.3', method='M05.3b', utc=datetime.now(timezone.utc).isoformat(),
        system=platform.platform(), python=platform.python_version(), node=version('node','-v'),
        engine=json.loads((ROOT/'display/node_modules/@xterm/headless/package.json').read_bytes())['version'],
        tmux=version('tmux','-V'), screen=version('screen','-v'),
        binaries={name:digest(Path(shutil.which(name))) for name in ('screen','tmux')},
        tools={str(p.relative_to(ROOT)):digest(p) for p in [HERE, PANE, GRID, ROOT/'display/package-lock.json',
               HERE.with_name('audience.py'), HERE.with_name('handoff.py')]}, cases=[])
    with open(output,'x') as out:
        try:
            for hops,setting in [(['tmux'],'off'),(['tmux'],'on'),(['screen'],'off'),
                                 (['tmux','screen'],'on'),(['screen','tmux'],'on')]:
                for name in ['native','bel','st','forward']:
                    study['cases'].append(observe(hops,setting,name))
        except BaseException as error:
            study['failure'] = dict(arm=hops, error=type(error).__name__)
            raise
        finally:
            print(json.dumps(study,indent=2), file=out)


if __name__ == '__main__':
    if sys.argv[1] == '--seat':
        seat(sys.argv[2:])
    else:
        main(sys.argv[1])
