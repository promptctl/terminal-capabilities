"""M13.11. Drive one private kitty window on macOS or a disposable Ubuntu X server."""
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import termios

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/'foundations'), str(HERE.parent/'windows')]
from surface import PROFILE, capture, digest, emit

MAC = sys.platform == 'darwin'
EXE = Path('/Applications/kitty.app/Contents/MacOS/kitty') if MAC else Path(shutil.which('kitty') or 'kitty')
REMOTE = EXE.with_name('kitten') if MAC else EXE
CHILD = HERE.parent/'windows/child.py'


def run(*args):
    return subprocess.check_output(args, timeout=4, stdin=subprocess.DEVNULL).decode().strip()


def wait(test, proc, seconds=10):
    end = time.monotonic()+seconds
    while proc.poll() is None and time.monotonic() < end:
        result = test()
        if result:
            return result
        time.sleep(.08)
    if proc.poll() is not None:
        raise ChildProcessError('terminal exited before the barrier')
    raise TimeoutError('child or desktop barrier')


def raster(root, pid, display):
    if MAC:
        from AppKit import NSRunningApplication
        app = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
        if not app or not app.isActive():
            raise RuntimeError('inactive application')
        return capture(root)
    if run('xdotool', 'getactivewindow') != display or run('xdotool', 'getwindowpid', display) != str(pid):
        raise RuntimeError('unpaired X window')
    from PIL import Image
    data = subprocess.check_output(['import', '-window', display, 'png:-'], timeout=4)
    return Image.open(BytesIO(data)).convert('RGB')


def observe(root, proc, result):
    from host import patches

    def remote(*args):
        return run(REMOTE, '@', '--to', 'unix:'+str(root/'rc'), *args)

    def window():
        desktop, = json.loads(remote('ls'))
        tab, = desktop['tabs']
        pane, = tab['windows']
        if expected != pane['pid'] or not pane['is_focused']:
            raise RuntimeError('unpaired terminal')
        return dict(id=pane['id'], grid=[pane['columns'], pane['lines']])

    result['stage'] = 'launch'
    wait((root/'ready').exists, proc)
    expected = int((root/'child.pid').read_text())
    if MAC:
        display = None
        from AppKit import NSRunningApplication, NSApplicationActivateIgnoringOtherApps
        NSRunningApplication.runningApplicationWithProcessIdentifier_(proc.pid).activateWithOptions_(
            NSApplicationActivateIgnoringOtherApps)
    else:
        display, = run('xdotool', 'search', '--onlyvisible', '--pid', str(proc.pid)).splitlines()
        run('xdotool', 'windowactivate', '--sync', display)
    result['stage'] = 'pair'
    time.sleep(.4)
    first = window()
    match = 'id:'+str(first['id'])

    def measure():
        before = window()
        image = raster(root, proc.pid, display)
        if window() != before or before['id'] != first['id']:
            raise RuntimeError('changed recipient')
        return dict(**patches(image), **before, focused=True)

    result['blank'] = measure()
    for i, phase in enumerate(('first', 'second'), 1):
        if i == 2:
            result['stage'] = 'resize'
            remote('resize-os-window', '--match', match, '--unit', 'cells', '--width', '92', '--height', '28')
            wait(lambda: window()['grid'] != first['grid'], proc)
            time.sleep(.4)
        result['stage'] = phase
        (root/f'draw{i}').touch()
        wait((root/phase).exists, proc)
        result[phase] = measure()
    result['stage'] = 'key'
    remote('send-text', '--match', match, 'x')
    result['sent'] = '78'
    proc.wait(timeout=10)
    result['stage'] = 'completed'


@contextmanager
def private_pty(endpoint, data):
    # [LAW:single-enforcer] Only the paired foreground child can acquire and restore this disposable PTY.
    data.update(size=list(endpoint.grid()), term=os.environ['TERM'], foreground=endpoint.foreground())
    if not data['foreground'] or os.ttyname(0) != os.ttyname(1):
        raise RuntimeError('expected foreground child')
    try:
        endpoint.enter(None)
        emit(b'\x1b[?25l\x1b[2J')
        yield
    finally:
        try:
            emit(b'\x1b[0m\x1b[?25h')
        finally:
            termios.tcsetattr(0, termios.TCSAFLUSH, endpoint.initial)
            data['restored'] = termios.tcgetattr(0) == endpoint.initial


def guest(root, case):
    import fcntl
    import struct
    from child import Endpoint, await_host, publish, receive, sample

    endpoint = Endpoint()
    data = dict(case=case, tty=[os.isatty(i) for i in range(3)], samples=[], before=endpoint.modes(),
                system=platform.system(), kernel=platform.release(), sha256=digest(CHILD),
                wsl='microsoft' in platform.release().lower())
    try:
        # [LAW:effects-at-boundaries] One isolated PTY, no shell or second input owner.
        with private_pty(endpoint, data):
            data['active'] = endpoint.modes()
            (root/'child.pid').write_text(str(os.getpid()))
            (root/'ready').touch()
            for index, phase in enumerate(('first', 'second'), 1):
                await_host(root, f'draw{index}')
                data['samples'].append(sample(root, endpoint, phase))
                (root/phase).touch()
            data['key'] = receive(endpoint, time.monotonic_ns()+15_000_000_000, root, key=True)
            data['pending'], = struct.unpack('i', fcntl.ioctl(0, termios.FIONREAD, bytes(4)))
        data['after'] = endpoint.modes()
        data['completed'] = data['restored'] and data['pending'] == 0 and data['key'] == '78'
    finally:
        publish(root/'child.json', data)
    return int(not data['completed'])


def collect():
    start = time.monotonic_ns()
    profile = [x for x in PROFILE if MAC or not x.startswith('macos_')]
    result = dict(question='Q13.1', method='M13.11b', utc=datetime.now(timezone.utc).isoformat(),
                  stage='setup', profile=profile, platform=platform.platform(), python=platform.python_version(),
                  run=os.getenv('GITHUB_RUN_ID'), source=digest(HERE))
    with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
        root = Path(tmp)
        env = dict(HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp, PATH='/opt/homebrew/bin:/usr/bin:/bin',
                   LANG='en_US.UTF-8' if MAC else 'C.UTF-8', SHELL='/bin/sh')
        if not MAC:
            env.update({k: os.environ[k] for k in ('DISPLAY', 'XAUTHORITY', 'DBUS_SESSION_BUS_ADDRESS') if k in os.environ})
            env.update(LIBGL_ALWAYS_SOFTWARE='1')
        cmd = [EXE, '--config', 'NONE', '--listen-on', 'unix:'+str(root/'rc')]
        for setting in profile:
            cmd.extend(['-o', setting])
        cmd.extend(['--', sys.executable, '-IB', HERE, '--guest', root, 'kitty-mac' if MAC else 'kitty-ubuntu'])
        # [LAW:no-silent-failure] A failed launch is an observation about setup, never a terminal rejection.
        proc = None
        try:
            result['kitty'] = run(EXE, '--version')
            result.update(system=run('sw_vers') if MAC else run('lsb_release', '-ds'),
                          build=run('sw_vers', '-buildVersion') if MAC else run('dpkg-query', '-W', 'kitty'),
                          commit=run('git', 'rev-parse', 'HEAD'), pillow=version('pillow'),
                          executable=digest(EXE), remote=digest(REMOTE),
                          host=digest(CHILD.with_name('host.py')), harness=digest(ROOT/'foundations/surface.py'))
            result['stage'] = 'launch'
            proc = subprocess.Popen(cmd, env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            (root/'owner').write_text(str(proc.pid))
            observe(root, proc, result)
        except Exception as error:
            result['failure'] = type(error).__name__
            print(result['stage'], repr(error), file=sys.stderr)
        finally:
            # [LAW:effects-at-boundaries] The child restores its own termios before the private window closes.
            if proc is not None and proc.poll() is None:
                (root/'abort').touch()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    result['forced'] = True
                    proc.wait(timeout=4)
            if (root/'child.json').exists():
                result['child'] = json.loads((root/'child.json').read_bytes())
            result['closed'] = proc is not None and proc.poll() is not None
            if proc is not None:
                result['exit'] = proc.returncode
    return dict(result, removed=not root.exists(), elapsed_ns=time.monotonic_ns()-start)


if __name__ == '__main__':
    if sys.argv[1] == '--guest':
        raise SystemExit(guest(Path(sys.argv[2]), sys.argv[3]))
    data = collect()
    with open(sys.argv[1], 'x') as out:
        print(json.dumps(data, indent=1), file=out)
    print(data['stage'], data.get('exit'), data.get('child', {}).get('key'))
    raise SystemExit(int(data['stage'] != 'completed' or data['exit'] != 0 or
                         not data.get('child', {}).get('completed')))
