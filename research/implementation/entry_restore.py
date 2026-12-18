"""M18.4. Explicitly restore a custom entry while a distinct preview is still active."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'foundations'))
import surface

OSC = b'\x1b]4;67;'
ST = b'\x1b\\'
REPORT = rb'\x1b\]4;67;(rgb:[a-fA-F0-9]{4}/[a-fA-F0-9]{4}/[a-fA-F0-9]{4})(?:\x07|\x1b\\)'


def observe(root, route, row):
    with surface.owner(row):
        row['warmup'] = surface.ask(b'\x1b[3;7H\x1b[6n', rb'\x1b\[3;7R', 1)
        steps = row['steps'] = {}

        def inspect(key, value=None, prefix=b''):
            command = prefix + (OSC + value + ST if value else b'')
            step = steps[key] = surface.ask(command + OSC + b'?' + ST, REPORT, .3)
            return re.fullmatch(REPORT, bytes.fromhex(step['reply']))[1]

        initial = inspect('initial')
        try:
            saved = inspect('custom', b'#123456')
            try:
                inspect('changed', b'#abcdef', b'\x1b]30001' + ST)
            finally:
                inspect('popped', prefix=b'\x1b]30101' + ST)
            try:
                inspect('preview', b'#abcdef')
                raise InterruptedError('controlled interruption')
            except InterruptedError as error:
                row['reason'] = str(error)
            finally:
                inspect('recovered', saved)
        finally:
            inspect('restored', initial)
        row['end'] = surface.ask(b'\x1b[6n', rb'\x1b\[3;7R', .3)


if __name__ == '__main__':
    surface.run('Q18.2', 'M18.4', observe)
