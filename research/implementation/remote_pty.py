"""M06.7c. One writer runs unchanged in either PTY; the host samples a separate display."""
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import select
import shlex
import struct
import subprocess
import sys
import tempfile
import termios
import time
import tty
import uuid

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
ESC = b'\x1b'
REQUEST = ESC + b'[3;7H' + ESC + b'[6n'
CPR = ESC + b'[3;7R'
NEXT = b'z' + ESC + b'[200~NEXT' + ESC + b'[201~'
GRID = struct.pack('HHHH', 24, 80, 0, 0)
DEADLINE_NS = 400_000_000
QUIET_NS = 50_000_000
ORDER = ('prompt', 'held', 'prompt', 'suppressed', 'prompt', 'held')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity():
    return dict(system=platform.platform(), machine=platform.machine(), python=platform.python_version(),
                build=subprocess.check_output(['/usr/bin/sw_vers', '-buildVersion'], text=True, timeout=4).strip())


def first_frame(key):
    return (ESC + b'[HREADY-' + key.encode() + ESC + b'[2;1H' +
            ESC + b'[48;2;11;197;113m    ' + ESC + b'[0m')


def marker(name, key):
    return ESC + b'[5;1H' + name.encode() + b'-' + key.encode()


def send(fd, data):
    stamp = time.monotonic_ns()
    if os.write(fd, data) != len(data):
        raise RuntimeError('Short write')
    return stamp


def read(fd, *, timeout, size=None, end=None):
    deadline = time.monotonic_ns() + timeout
    entries, data = [], bytearray()
    while size is None or len(data) < size:
        if end and data.endswith(end):
            break
        left = (deadline - time.monotonic_ns()) / 1e9
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            break
        chunk = os.read(fd, 8192 if size is None else size-len(data))
        if not chunk:
            break
        if len(data) + len(chunk) > 16384:
            raise RuntimeError('Excess terminal bytes')
        data.extend(chunk)
        entries.append(dict(ns=time.monotonic_ns(), hex=chunk.hex()))
    return bytes(data), entries


def require(condition, label):
    if not condition:
        raise ValueError(label)


def peer(key, arm, output, direct):
    if direct:
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    with open('/dev/tty', 'rb', buffering=0) as ctty:
        paired = (os.isatty(0) and os.isatty(1) and os.ttyname(0) == os.ttyname(1) and
                  os.tcgetpgrp(ctty.fileno()) == os.getpgrp() == os.tcgetpgrp(0))
    require(paired, 'unpaired foreground')
    original = termios.tcgetattr(0)
    size = fcntl.ioctl(0, termios.TIOCGWINSZ, b'\0'*8)
    result = dict(trial=key, arm=arm, generation=1, peer=identity(), source=sha(HERE))
    try:
        fcntl.ioctl(0, termios.TIOCSWINSZ, GRID)
        tty.setraw(0)
        raw = termios.tcgetattr(0)
        require(raw[3] & (termios.ICANON | termios.ECHO | termios.ISIG) == 0, 'raw mode')
        result['setup'] = dict(paired=paired, foreground=True, raw=True, terminal=os.environ['TERM'],
                               grid=list(struct.unpack('HHHH', fcntl.ioctl(0,termios.TIOCGWINSZ,b'\0'*8)))[:2])
        result['frame_ns'] = send(1, first_frame(key))
        go, result['start'] = read(0, timeout=5_000_000_000, size=1)
        require(go == b'g', 'start control')
        result['commit_ns'] = send(1, REQUEST)
        first, result['initial'] = read(0, timeout=DEADLINE_NS, size=1 if arm == 'held' else len(CPR))
        result['initial_end_ns'] = time.monotonic_ns()
        require(first == {'prompt':CPR,'held':b'c','suppressed':b''}[arm], 'initial peer outcome')
        result['cancel_ns'] = result['initial'][-1]['ns'] if arm == 'held' else None
        result['successor_generation'] = 2
        result['ready_ns'] = send(1, marker('HANDOFF', key))
        _data, result['successor'] = read(0, timeout=5_000_000_000,
            size=len(NEXT) + (len(CPR) if arm == 'held' else 0))
        result['quiet_start_ns'] = time.monotonic_ns()
        _tail, result['quiet'] = read(0, timeout=QUIET_NS)
        result['quiet_end_ns'] = time.monotonic_ns()
    finally:
        termios.tcsetattr(0, termios.TCSAFLUSH, original)
        fcntl.ioctl(0, termios.TIOCSWINSZ, size)
        actual = termios.tcgetattr(0)
        actual_size = fcntl.ioctl(0,termios.TIOCGWINSZ,b'\0'*8)
        result['restore'] = dict(changed=[i for i, (a, b) in enumerate(zip(original, actual)) if a != b],
            local_flags=original[3] ^ actual[3], before_size=size.hex(), after_size=actual_size.hex())
        result['restored'] = actual==original and actual_size==size
    with Path(output).open('x') as handle:
        json.dump(result, handle)
    send(1, marker('DONE', key))


class Display:
    def __init__(self):
        self.proc = subprocess.Popen(['node', str(HERE.with_name('remote-display.mjs')), str(ROOT/'display')],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.identity = self.take()

    def take(self, seconds=5):
        if not select.select([self.proc.stdout], [], [], seconds)[0]:
            raise TimeoutError('display control')
        return json.loads(self.proc.stdout.readline())

    def request(self, **msg):
        self.proc.stdin.write((json.dumps(msg) + '\n').encode())
        self.proc.stdin.flush()
        return self.take()

    def close(self):
        self.proc.stdin.close()
        try:
            result = self.take(6)
            require(self.proc.wait(timeout=5) == 0 and result == dict(closed=True,errors=[]), 'display exit')
            return result
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=3)


def run_trial(path, arm, actual, display, exe, tools):
    key = uuid.uuid4().hex[:12]
    case = dict(trial=key, arm=arm, path=path, generation=1, observer=tools)
    with tempfile.TemporaryDirectory(dir='/tmp') as scratch, ExitStack() as cleanup:
        case['launch_ns'] = time.monotonic_ns()
        if path == 'direct':
            master, slave = os.openpty()
            cleanup.callback(os.close, slave)
            cleanup.callback(os.close, master)
            output = str(Path(scratch)/key)
            command = [exe, '-IB', str(HERE), '--peer', key, arm, output, 'direct']
            proc = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=subprocess.PIPE,
                                    start_new_session=True, env={**os.environ,'TERM':'xterm-256color'})
            rd = wr = master
        else:
            output = actual['directory'] + '/' + key
            command = shlex.join(['env', 'TERM=xterm-256color', '/usr/bin/python3', '-IB', actual['source'],
                                   '--peer', key, arm, output, 'ssh'])
            proc = subprocess.Popen([*actual['ssh'], '-tt', actual['login'], command],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            rd, wr = proc.stdout.fileno(), proc.stdin.fileno()

        def finish():
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=3)
        cleanup.callback(finish)

        def receive(expected):
            data, chunks = read(rd, timeout=5_000_000_000, end=expected)
            require(data == expected, 'unexpected wire frame')
            return dict(hex=data.hex(), read=chunks)

        case['blank'] = display.request(reset=True, sample=True)
        case['frame'] = receive(first_frame(key))
        case['paint'] = display.request(hex=case['frame']['hex'], sample=True)
        case['paint_ns'] = time.monotonic_ns()
        case['go_ns'] = send(wr,b'g')
        case['query'] = receive(REQUEST)
        case['parsed'] = display.request(hex=case['query']['hex'])
        case['parsed_ns'] = time.monotonic_ns()
        require(case['parsed']['replies'] == [CPR.hex()], 'wrong parser reply')
        response = bytes.fromhex(case['parsed']['replies'][0])
        case['release_ns'] = send(wr,response) if arm == 'prompt' else None
        case['cancel_send_ns'] = send(wr,b'c') if arm == 'held' else None
        case['handoff'] = receive(marker('HANDOFF',key))
        later = response + NEXT if arm == 'held' else NEXT
        stamp = send(wr,later)
        case['input'] = dict(ns=stamp,hex=later.hex())
        if arm == 'held':
            case['release_ns'] = stamp
        case['done'] = receive(marker('DONE',key))
        case['exit'] = proc.wait(timeout=5)
        case['stderr_empty'] = not proc.stderr.read(1)
        require(case['exit'] == 0 and case['stderr_empty'], 'PTY exit')
        if path == 'direct':
            case['application'] = json.loads(Path(output).read_bytes())
        else:
            command = shlex.join(['/bin/cat',output])
            received = subprocess.check_output([*actual['ssh'], actual['login'], command], timeout=5)
            case['application'] = json.loads(received)
        return case


def collect(config, destination):
    config = json.loads(Path(config).read_bytes())
    tools = {p.name: sha(p) for p in (HERE, HERE.with_name('remote-display.mjs'), ROOT/'display/package-lock.json')}
    study = dict(question='Q06.1',method='M06.7c',utc=datetime.now(timezone.utc).isoformat(),
        host=identity(), guest=config['guest'], tools=tools, cases=[])
    with Path(destination).open('x') as out:
        screen = None
        try:
            screen = Display()
            study['display'] = screen.identity
            for arm in ORDER:
                for path in ('direct','ssh-guest'):
                    study['cases'].append(run_trial(path,arm,config,screen,sys.executable,tools))
        except Exception as error:
            study['failure'] = dict(kind=type(error).__name__,
                arm=locals().get('arm'), path=locals().get('path'), completed=len(study['cases']))
            raise
        finally:
            try:
                if screen is not None:
                    study['teardown'] = screen.close()
            finally:
                json.dump(study,out,indent=2)
                out.write('\n')


if __name__ == '__main__':
    if sys.argv[1] == '--peer':
        _, key, arm, output, mode = sys.argv[1:]
        peer(key,arm,output,mode=='direct')
    else:
        collect(*sys.argv[2:])
