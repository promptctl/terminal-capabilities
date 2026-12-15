"""Hold the private slave through Ink exit, independently of the collector's own terminal."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import pty
import select
import shutil
import subprocess as sp
import tempfile
import termios
import time

ROOT = Path(__file__).parents[1]


def flags(fd):
    attrs = termios.tcgetattr(fd)
    return [time.monotonic_ns(), *attrs[:4]]


def trial(root, source, route):
    path = root/route
    path.mkdir()
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (24,80))
    sample = dict(route=route, before=flags(slave), sent=[], output=[])
    child = None

    def session():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY,0)
        os.tcsetpgrp(0, os.getpgrp())

    def send(data):
        sample['sent'].append([time.monotonic_ns(),data.hex()])
        if os.write(master,data) != len(data):
            raise ValueError('short write')

    def await_state(name, condition):
        deadline = time.monotonic() + 4
        while not condition():
            if time.monotonic() > deadline:
                raise TimeoutError(name)
            if select.select([master],[],[],.02)[0]:
                sample['output'].append([time.monotonic_ns(),os.read(master,32768).hex()])
        sample[name] = flags(slave)

    try:
        child = sp.Popen(['node',str(root/'key-events-app.mjs'),str(path),'report.json'],
                         stdin=slave,stdout=slave,stderr=sp.PIPE,cwd=root,preexec_fn=session,
                         env=dict(HOME=str(root),PATH=os.environ['PATH'],TERM='xterm-kitty',LANG='en_US.UTF-8'))
        await_state('ready', lambda: b'KEY EVENTS E61' in b''.join(bytes.fromhex(d) for _,d in sample['output']))
        send(b'x')
        await_state('active',lambda: (path/'public-events.jsonl').exists())
        send(bytes.fromhex(source['suspend_key']['forwarded_hex']))
        await_state('suspended',lambda: (path/'suspended').exists())
        (path/'resume').touch()
        await_state('resumed',lambda: (path/'resumed').exists())
        (path/'cancel').touch()
        send(bytes.fromhex(source['cancel_key']['forwarded_hex']))
        await_state('exited', lambda: child.poll() is not None)
        sample['exit'] = child.returncode
        sample['stderr'] = child.stderr.read().hex()
        sample['events'] = json.loads((path/'report.json').read_bytes())['events']
        send(b'NEXT\n')
        sample['next'] = os.read(slave,256).hex() if select.select([slave],[],[],.5)[0] else ''
    except (TimeoutError, OSError) as error:
        sample['failure'] = str(error)
    finally:
        if child is not None and child.poll() is None:
            child.kill()
            child.wait(timeout=2)
        os.close(master)
        os.close(slave)
        sample['closed'] = True
    return sample


if __name__ == '__main__':
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    source = ROOT/'evidence/E61d.json'
    runs = json.loads(source.read_bytes())['runs']
    with tempfile.TemporaryDirectory(prefix='tc-ink-') as tmp:
        root = Path(tmp)
        for name in ('package.json','package-lock.json'):
            shutil.copy2(ROOT/'ink'/name,root/name)
        app = root/'key-events-app.mjs'
        shutil.copy2(ROOT/'display'/app.name,app)
        sp.run(['npm','ci','--ignore-scripts','--offline','--no-audit','--no-fund'],cwd=root,check=True,
               capture_output=True,timeout=60)
        data = dict(question='Q17.1',method='M17.2b',utc=time.strftime('%FT%TZ',time.gmtime()),
                    recorder=digest(Path(__file__)),source=digest(source),app=digest(app),
                    lock=digest(root/'package-lock.json'),system=platform.platform(),python=platform.python_version(),
                    node=sp.check_output(['node','-v']).decode().strip(), masks={name:getattr(termios,name)
                    for name in ('ICANON','ECHO','ISIG')},
                    trials=[trial(root,run['child']['lifecycle'],name) for name,run in runs.items()])
    data['removed'] = not root.exists()
    print(json.dumps(data,indent=2))
