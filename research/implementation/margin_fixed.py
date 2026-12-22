"""Q09.1 M09.3c. Withdraw the edge comparison when the private grid changes."""
from pathlib import Path
import os
import signal
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from margin_settled import settled, surface


def fixed(root, route, row):
    row['settled'] = surface.digest(Path(__file__).with_name('margin_settled.py'))
    events = row['resize'] = []
    original = signal.signal(signal.SIGWINCH, lambda *_: events.append(list(os.get_terminal_size(1))))
    try:
        settled(root, route, row)
        row['final_size'] = list(os.get_terminal_size(1))
    finally:
        signal.signal(signal.SIGWINCH, original)


if __name__ == '__main__':
    surface.run('Q09.1', 'M09.3c', fixed)
