"""M01.3. Sample OSC 10 and 11 in disposable, unattached tmux servers."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]/'foundations'))
import surface


def child(root):
    if os.environ['TMUX'].split(',')[0] != str(root/'s'):
        raise RuntimeError('wrong server')
    subprocess.run(['tmux','wait-for','configured'], check=True, timeout=5)
    result = {}
    with surface.owner(result):
        result['start'] = surface.ask(b'\x1b[3;7H\x1b[6n', rb'\x1b\[3;7R')
        for number in (10,11):
            prefix = b'\x1b]' + str(number).encode() + b';'
            result[number] = surface.ask(prefix+b'?\x07', rb'(?:\x1b\](?:10|11);rgb:[\da-fA-F/]+(?:\x07|\x1b\\))?', .15)
        result['end'] = surface.ask(b'\x1b[6n', rb'\x1b\[3;7R')
    (root/'result').write_text(json.dumps(result))


def pane(style):
    with tempfile.TemporaryDirectory(dir='/tmp') as folder:
        root = Path(folder)
        def command(*args):
            proc = subprocess.run(['tmux','-f','/dev/null','-S',str(root/'s'), *args],
                env={'PATH': os.environ['PATH'], 'TERM': 'xterm-256color'}, check=True,
                timeout=5, capture_output=True, text=True)
            return proc.stdout.strip()
        command('new-session','-d','-s','study',sys.executable,'-IB',str(HERE),folder)
        row = dict(style=style)
        try:
            command('set-option','-w','remain-on-exit','on')
            for key in ('window-style','window-active-style'):
                if style != 'default':
                    command('set-option','-w',key,style)
            # [LAW:no-ambient-temporal-coupling] No query can precede this independent readback.
            facts = command('display-message','-p','#{version}|#{session_attached}|#{window-style}|#{window-active-style}')
            row['facts'] = facts.split('|')
            if row['facts'] != ['3.8a','0',style,style]:
                raise RuntimeError(facts)
            command('wait-for','-S','configured')
            deadline = time.monotonic()+8
            while command('display-message','-p','#{pane_dead}') != '1':
                if time.monotonic() >= deadline:
                    raise TimeoutError('pane exit')
                time.sleep(.04)
            row['exit'] = command('display-message','-p','#{pane_dead_status}')
            row['child'] = json.loads((root/'result').read_bytes())
        except Exception as error:
            row['error'] = str(error)
        finally:
            command('kill-session','-t','=study')
    row['removed'] = not root.exists()
    return row


if __name__ == '__main__':
    if len(sys.argv) > 1:
        child(Path(sys.argv[1]))
    else:
        fg, bg = 'fg=#e8d8c8', 'bg=#123456'
        record = dict(question='Q01.3', method='M01.3', utc=datetime.now(timezone.utc).isoformat(),
            system=platform.platform(), python=platform.python_version(), recorder=surface.digest(HERE),
            harness=surface.digest(surface.__file__), rows=[pane(style) for style in (
                'default',fg,bg,fg+','+bg,fg+',bg=#abcdef')])
        print(json.dumps(record, indent=2))
        sys.exit(any('error' in row for row in record['rows']))
