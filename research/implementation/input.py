"""M28.3. Host mode changes on a private controlling terminal, observed before fixture cleanup."""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import platform
import select
import signal
import subprocess
import sys
import termios
import tty

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from handoff import configured, digest


def line(stream):
    if not select.select([stream], [], [], 5)[0]:
        raise TimeoutError('caller barrier')
    return json.loads(stream.readline())


def flags(slave):
    value = termios.tcgetattr(slave)[3]
    return dict(canonical=bool(value & termios.ICANON), echo=bool(value & termios.ECHO),
                signals=bool(value & termios.ISIG))


def run(node, case):
    # [LAW:effects-at-boundaries] This supervisor runs in a fresh session and outlives the caller.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    master, slave = os.openpty()
    original = termios.tcgetattr(slave)
    control = None
    try:
        if case != 'absent':
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            control = os.open('/dev/tty', os.O_RDWR)
        if case == 'inherited':
            tty.setraw(slave, termios.TCSANOW)
        entry = termios.tcgetattr(slave)
        mode = flags(slave)
        grant = case in ('acquired', 'failure')
        facts = dict(handle='tty', foreground=control is not None and os.tcgetpgrp(control) == os.getpgrp(),
                     reader='denied' if case == 'denied' else 'caller', termios=mode,
                     change='allow' if grant else 'deny')
        args = [node, 'input.mjs', str(control) if control is not None else '-', json.dumps(facts),
                'fail' if case == 'failure' else 'ok']
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              bufsize=0, pass_fds=() if control is None else (control,)) as caller:
            try:
                caller.stdin.write(b'dataset\n')
                caller.stdin.close()
                decision = line(caller.stdout)
                binding = decision['action'].get('binding', {})
                change = binding.get('mode') == 'acquire'
                if change and not grant:
                    raise ValueError('ungranted acquisition')
                try:
                    if change:
                        tty.setraw(slave, termios.TCSANOW)
                    active = flags(slave)
                    stimulus = b'' if not binding else b'yes\n' if binding['mode'] == 'line' else b'k'
                    if stimulus and os.write(master, stimulus) != len(stimulus):
                        raise RuntimeError('short write')
                    observed = line(caller.stdout)
                finally:
                    if change:
                        termios.tcsetattr(slave, termios.TCSANOW, entry)
                caller.wait(timeout=5)
                if caller.returncode or caller.stderr.read() or caller.stdout.read():
                    raise RuntimeError('caller exit or extra bytes')
            finally:
                if caller.poll() is None:
                    caller.kill()
        after = termios.tcgetattr(slave)
        if os.write(master, b'NEXT\n') != 5 or not select.select([slave], [], [], 5)[0]:
            raise RuntimeError('successor barrier')
        successor = os.read(slave, 32)
        row = dict(case=case, decision=decision, observed=observed, entry=mode, active=active,
                   handoff=flags(slave), preserved=configured(entry) == configured(after), changed=change,
                   stimulus=stimulus.hex(), successor=successor.hex(), exit=caller.returncode)
    finally:
        termios.tcsetattr(slave, termios.TCSANOW, original)
        restored = configured(original) == configured(termios.tcgetattr(slave))
        if control is not None:
            os.close(control)
        os.close(slave)
        os.close(master)
    return dict(row, restored=restored)


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        print(json.dumps(run(*sys.argv[2:])))
    else:
        node, version, sha, package, dest = sys.argv[1:]
        trials = [json.loads(subprocess.check_output([sys.executable, '-IB', HERE, 'child', node, case],
                  start_new_session=True, timeout=16))
                  for case in ['line', 'acquired', 'inherited', 'denied', 'absent', 'failure']]
        record = dict(question='Q28.1', method='M28.3', utc=datetime.now(timezone.utc).isoformat(),
                      package=package, sha256=sha, node=version, python=platform.python_version(),
                      system=platform.platform(), recorder=digest(HERE), caller=digest(Path('input.mjs')),
                      helper=digest(HERE.with_name('handoff.py')), trials=trials)
        with open(dest, 'x') as handle:
            json.dump(record, handle, indent=2)
            handle.write('\n')
