"""M03.5b. Two additional controls after the linked style and Screen index changed."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe import digest, environment, save
from spans import cases


def controls():
    for row in cases():
        data = bytes.fromhex(row['emitted'])
        if row['name'] == 'tint':
            yield dict(host=row['host'], name='red', emitted=data.replace(b'[4:3m', b'[4m').hex())
        if row['name'] == 'single':
            yield dict(host=row['host'], name='yellow', emitted=data.replace(b'[38;5;226m', b'[33m').hex())


if __name__ == '__main__':
    save(sys.argv[1], dict(question='Q03.1', method='M03.5b', recorder=digest(__file__),
                           source=digest(Path(__file__).with_name('spans.py')), **environment()), controls())
