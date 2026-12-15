"""Use tmux's own pane and window readbacks on a disposable session."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time


def run():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        command = ['tmux', '-S', str(root/'socket'), '-f', '/dev/null']
        env = dict(PATH=os.environ['PATH'], HOME=directory, SHELL='/bin/sh', TERM='xterm-256color')

        def call(*args):
            return subprocess.check_output(command + list(args), env=env, timeout=4, text=True).strip()

        result = dict(question='Q14.1', method='M14.4', utc=datetime.now(timezone.utc).isoformat(),
                      python=platform.python_version(), system=platform.platform(), tmux=call('-V'),
                      recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), rows=[])
        call('new-session', '-d', '-s', 'private', '-n', 'window', '-x', '80', '-y', '24',
             sys.executable, '-IB', str(Path(__file__).resolve()), 'child')
        try:
            for label in ['custom', 'preview', 'shell', 'custom']:
                start = time.monotonic_ns()
                call('send-keys', '-t', 'private', '-l', label)
                call('send-keys', '-t', 'private', 'Enter')
                index = len(result['rows'])
                while time.monotonic_ns() - start < 2_000_000_000:
                    body = call('capture-pane', '-t', 'private', '-p')
                    if f'MARK{index}' in body:
                        break
                    time.sleep(.01)
                else:
                    raise ValueError('marker')
                result['rows'].append(dict(label=label, body=body, ns=time.monotonic_ns()-start,
                    surface=call('display-message', '-t', 'private', '-p', '#{pane_title}|#{window_name}|#{pane_width}')))
        finally:
            call('kill-session', '-t', 'private')
        result['gone'] = subprocess.run(command + ['has-session', '-t', 'private'], env=env,
                                        capture_output=True, timeout=3).returncode != 0
    result['removed'] = not root.exists()
    return result


if __name__ == '__main__':
    if sys.argv[1:] == ['child']:
        for i, line in enumerate(sys.stdin):
            print('\x1b]2;' + line.strip() + '\x07' + f'MARK{i}', flush=True)
    else:
        print(json.dumps(run(), indent=2))
