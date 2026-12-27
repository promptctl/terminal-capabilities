"""Install observer and a private, foreground Node dashboard with two real data pipes."""
from pathlib import Path
import sys


def dashboard():
    import fcntl
    import json
    import os
    import subprocess
    import termios
    import tty
    import signal

    master, slave = os.openpty()
    os.setsid()
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    saved = termios.tcgetattr(slave)
    try:
        tty.setraw(slave)
        termios.tcsetwinsize(slave, (6, 16))
        before = termios.tcgetattr(slave)

        # The host controls the master and pumps the slave once per prescribed input fragment.
        with subprocess.Popen([sys.argv[2], 'connection.mjs', 'dashboard', str(master), str(slave)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              pass_fds=(master, slave)) as child:
            flags = before[3]
            mode = dict(canonical=bool(flags & termios.ICANON), echo=bool(flags & termios.ECHO),
                        signals=bool(flags & termios.ISIG), vmin=before[6][termios.VMIN], vtime=before[6][termios.VTIME])
            facts = dict(foreground=os.tcgetpgrp(slave) == os.getpgid(child.pid), termios=mode, fixture=json.load(sys.stdin))
            try:
                stdout, stderr = child.communicate(json.dumps(facts).encode(), timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                raise
            if child.returncode:
                raise ValueError(stderr.decode())
            print(json.dumps(dict(foreground=facts['foreground'], mode=mode, unchanged=before == termios.tcgetattr(slave),
                                  grid=termios.tcgetwinsize(slave), exit=child.returncode, data=stdout.decode(),
                                  app=json.loads(stderr))))
    finally:
        termios.tcsetattr(slave, termios.TCSANOW, saved)
        os.close(slave)
        os.close(master)


if sys.argv[1] == 'dashboard':
    dashboard()
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from drawing import run
    run('Q30.1', 'M30.6', 'cup el ed sc rc csr dl1 ri smcup rmcup', helpers=['renderer.mjs'],
        files=['evidence/E151.json', 'evidence/E65.json', 'evidence/E65b.json'])
