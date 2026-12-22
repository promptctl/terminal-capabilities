"""Q09.1 / M09.3. Is the next printable in the same place without an intervening report?"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'foundations'))
import surface

CPR = rb'(?:\x1b\[\d+;\d+R)*'


def ask(text):
    return surface.ask(text.encode() + b'\x1b[6n', CPR, .15)


def observe(root, route, row):
    with surface.owner(row):
        row['start'] = ask('\x1b[3;7H')
        row['calibrate'] = [ask('\x1b[5;1H' + text) for text in ['x', '中', 'e\u0301']]
        row['samples'] = []
        for text in ['a\u0308', '·', '🇫🇷', '👩‍🔬', 'A中a\u0308']:
            for column in [1, 80]:
                stimulus = f'\x1b[2J\x1b[5;{column}H{text}'
                row['samples'].append(dict(text=text, column=column, joined=ask(stimulus + 'Y'),
                                           separate=ask(stimulus), sentinel=ask('Y')))
        row['end'] = ask('\x1b[3;7H')


if __name__ == '__main__':
    surface.run('Q09.1', 'M09.3', observe)
