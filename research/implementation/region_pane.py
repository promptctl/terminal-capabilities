"""Read pane cells and terminal flags through the server, away from the write stream."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clients import running, wait_for_exit


def observe(frames):
    with tempfile.TemporaryDirectory(dir='/tmp') as directory, ExitStack() as stack:
        root = Path(directory)
        conf = root/'tmux.conf'
        conf.write_text('set -g status off\nset -g default-terminal xterm-256color\n')
        env = dict(HOME=directory, PATH=os.environ['PATH'], TERM='xterm-256color', SHELL='/bin/sh', LANG='C')
        def tmux(*args):
            return subprocess.check_output(['tmux', '-S', str(root/'s'), '-f', str(conf), *args],
                                           env=env, timeout=5, text=True).removesuffix('\n')
        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(root/'p'))
        listener.listen(1)
        listener.settimeout(5)
        tmux('new-session', '-d', '-s', 'lab', '-x', '16', '-y', '6', '/bin/sh', '-c',
             '"$1" -IB "$2" --pane "$3" && printf NEXT && sleep 6', 'editor', sys.executable,
             str(Path('clients.py').resolve()), str(root/'p'))
        pid = int(tmux('display-message', '-p', '#{pid}'))
        def cleanup():
            if running(pid):
                tmux('kill-session', '-t', 'lab')
                wait_for_exit(pid)
        stack.callback(cleanup)
        connection = stack.enter_context(listener.accept()[0])
        connection.settimeout(5)
        reader = stack.enter_context(connection.makefile('rb'))
        record = json.loads(reader.readline())

        def snapshot():
            fields = 'cursor_x cursor_y scroll_region_upper scroll_region_lower origin_flag wrap_flag history_size pane_width pane_height'
            raw = tmux('display-message', '-p', '|'.join('#{'+f+'}' for f in fields.split()))
            x, y, top, bottom, origin, wrap, base, width, height = map(int,raw.split('|'))
            lines = tmux('capture-pane', '-p', '-S', '-').split('\n')
            return dict(cursor=[x,y], region=[top,bottom], origin=bool(origin), wrap=bool(wrap),
                        base=base, grid=[width,height], lines=lines, ns=time.monotonic_ns())
        for key, data in frames.items():
            if data:
                connection.sendall(data.encode().hex().encode()+b'\n')
                if json.loads(reader.readline())['sent'] != data.encode().hex():
                    raise ValueError('writer')
            record[key] = snapshot()
        connection.sendall(b'stop\n')
        record.update(json.loads(reader.readline()))
        deadline = time.monotonic()+5
        while time.monotonic() < deadline:
            record['next'] = snapshot()
            if any(line.startswith('NEXT') for line in record['next']['lines']):
                break
            time.sleep(0.02)
    return dict(record, removed=not root.exists(), exited=not running(pid))


if __name__ == '__main__':
    print(json.dumps(observe(json.load(sys.stdin))))
