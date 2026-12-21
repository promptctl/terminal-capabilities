"""Q01.4. Run the installed example against a PTY parent and a private direct terminal."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import pty
import select
import socket
import subprocess
import sys
import termios
import time

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'foundations')]
from handoff import configured, digest, read_ready
import surface
import paint

FG = b'\x1b]10;rgb:11/22/33\x07'
BG = b'\x1b]11;rgb:ffff/ffff/ffff\x1b\\'


def receive(port):
    data = bytearray()
    while not data.endswith(b'\n'):
        if len(data) > 4096 or not (chunk := port.recv(4096)):
            raise ValueError('control barrier')
        data.extend(chunk)
    return json.loads(data)


def trial(node, mode, row):
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    start = time.monotonic_ns()
    try:
        observer, child = socket.socketpair()
        with observer, child:
            observer.settimeout(3)
            hint = '0;15' if mode == 'partial' else '7;0'
            row.update(hint=hint, canonical=bool(original[3] & termios.ICANON), echo=bool(original[3] & termios.ECHO))
            env = dict(TERM='xterm-256color', COLORFGBG=hint, CONTROL_FD=str(child.fileno()))
            with subprocess.Popen([node, 'simple.mjs', mode], stdin=subprocess.PIPE if mode == 'pipe-in' else slave,
                                  stdout=subprocess.PIPE if mode == 'pipe-out' else slave, stderr=subprocess.PIPE,
                                  pass_fds=[child.fileno()], env=env) as proc:
                child.close()
                try:
                    if proc.stdin:
                        proc.stdin.write(b'NEXT\n')
                        proc.stdin.close()
                    wire = b''
                    expected = 1 if mode == 'boolean' else 2
                    while wire.count(b'\x07') < expected:
                        ready = select.select([master, observer], [], [], 3)[0]
                        if master not in ready:
                            break
                        wire += os.read(master, 512)
                    row['query'] = wire.hex()
                    if wire:
                        flags = termios.tcgetattr(slave)[3]
                        row['raw'] = not flags & (termios.ICANON | termios.ECHO)
                        row['query_ns'] = time.monotonic_ns() - start
                    answer = {'keys': b'A'+BG+b'B'+FG+b'C', 'partial': FG, 'boolean': BG}.get(mode, b'')
                    row['inject'] = answer.hex()
                    if answer and (not wire or os.write(master, answer) != len(answer)):
                        raise ValueError('missing request or short injection')
                    row['handoff'] = receive(observer)
                    row['handoff_ns'] = time.monotonic_ns() - start
                    row['restored'] = configured(termios.tcgetattr(slave)) == configured(original)
                    row['extra'] = read_ready(master, .01).hex()
                    row['alive'] = proc.poll() is None
                    if mode in ('keys', 'silent'):
                        after = (BG if mode == 'silent' else b'') + b'NEXT\n'
                        row['after'] = after.hex()
                        if os.write(master, after) != len(after):
                            raise ValueError('short handoff')
                    observer.sendall(b'R')
                    if mode in ('keys', 'silent', 'pipe-in'):
                        row.update(receive(observer))
                    row['exit'] = proc.wait(timeout=3)
                    if proc.stdout:
                        row['pipe'] = proc.stdout.read().hex()
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
                        row['killed'] = True
                    row['diagnostics'] = proc.stderr.read().decode()[:500]
    finally:
        os.close(master)
        os.close(slave)
        row['closed'] = True


def observe(root, route, row, node, caller):
    with surface.owner(row):
        row['warmup'] = surface.ask(b'\x1b[3;7H\x1b[6n', rb'(?:\x1b\[\d+;\d+R)*', 1)
        if row['warmup']['reply'] != b'\x1b[3;7R'.hex():
            raise ValueError('cursor warmup')
        row.update(paint.defaults())
    original = termios.tcgetattr(0)
    observer, child = socket.socketpair()
    with observer, child:
        observer.settimeout(3)
        with subprocess.Popen([node, caller, 'kitty'], pass_fds=[child.fileno()],
                              env=dict(os.environ, CONTROL_FD=str(child.fileno()))) as proc:
            child.close()
            try:
                row['result'] = receive(observer)
                row['returned'] = configured(original) == configured(termios.tcgetattr(0))
                row['alive'] = proc.poll() is None
                observer.sendall(b'R')
                row['exit'] = proc.wait(timeout=3)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    row['killed'] = True


def collect(node, version, archive, package, dest):
    result = dict(question='Q01.4', method='M01.6', node=version, package=package, sha256=archive,
                  recorder=digest(__file__), caller=digest('simple.mjs'), paint=digest(here/'paint.py'),
                  handoff=digest(here/'handoff.py'),
                  system=platform.platform(), python=platform.python_version(),
                  utc=datetime.now(timezone.utc).isoformat(), cases={})
    with open(dest, 'x') as stream:
        try:
            for mode in ['keys', 'partial', 'silent', 'boolean', 'busy', 'pipe-in', 'pipe-out']:
                row = result['cases'][mode] = {}
                trial(node, mode, row)
            if version.startswith('v26.'):
                host = subprocess.run([sys.executable, '-IB', __file__, '/Applications/kitty.app', node,
                                       str(Path('simple.mjs').resolve())], stdout=subprocess.PIPE, timeout=30)
                result['host'] = json.loads(host.stdout)
                host.check_returncode()
        except BaseException as error:
            result['failure'] = type(error).__name__
            raise
        finally:
            json.dump(result, stream, indent=2)
            stream.write('\n')


if __name__ == '__main__':
    if len(sys.argv) == 6 and sys.argv[1] != '--child':
        collect(*sys.argv[1:])
    else:
        surface.run('Q01.4', 'M01.6', observe, routes=('direct',))
