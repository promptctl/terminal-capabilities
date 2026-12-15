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
import sys
import tempfile
import termios
import time

ROOT = Path(__file__).parents[1]


def flags(fd):
    attrs = termios.tcgetattr(fd)
    return [time.monotonic_ns(), *attrs[:4]]


# Hold the controlling session until the foreground child has exited and the next line is read.
if sys.argv[1:2] == ['--owner']:
    base = Path(sys.argv[2])
    exit_code = sp.call(['node',str(base.parent/'key-events-app.mjs'),str(base),'report.json'])
    (base/'exit.tmp').write_text(str(exit_code))
    (base/'exit.tmp').rename(base/'exit')
    while not (base/'done').exists():
        time.sleep(.01)
    sys.exit(0)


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
        child = sp.Popen([sys.executable,'-I',str(Path(__file__).resolve()),'--owner',str(path)],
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
        await_state('exited', lambda: (path/'exit').exists())
        sample['exit'] = int((path/'exit').read_text())
        sample['events'] = json.loads((path/'report.json').read_bytes())['events']
        send(b'NEXT\n')
        sample['next'] = os.read(slave,256).hex() if select.select([slave],[],[],.5)[0] else ''
        os.close(slave)
        slave = None
        (path/'done').touch()
        deadline = time.monotonic()+3
        while child.poll() is None:
            if time.monotonic() > deadline:
                raise TimeoutError('owner did not exit')
            if select.select([master],[],[],.03)[0]:
                data = os.read(master,32768)
                if not data:
                    break
                sample['output'].append([time.monotonic_ns(),data.hex()])
        sample['owner'] = child.wait(timeout=2)
        sample['stderr'] = child.stderr.read().hex()
    except (TimeoutError, sp.TimeoutExpired, OSError, termios.error) as error:
        sample['failure'] = str(error)
    finally:
        if child is not None and child.poll() is None:
            child.kill()
            child.wait(timeout=5)
        os.close(master)
        if slave is not None:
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
        data = dict(question='Q17.1',method='M17.2c',utc=time.strftime('%FT%TZ',time.gmtime()),
                    recorder=digest(Path(__file__)),source=digest(source),app=digest(app),
                    lock=digest(root/'package-lock.json'),system=platform.platform(),python=platform.python_version(),
                    node=sp.check_output(['node','-v']).decode().strip(), masks={name:getattr(termios,name)
                    for name in ('ICANON','ECHO','ISIG')},
                    trials=[trial(root,run['child']['lifecycle'],name) for name,run in runs.items()])
    data['removed'] = not root.exists()
    print(json.dumps(data,indent=2))
