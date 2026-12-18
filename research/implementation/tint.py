"""M03.4. Expose a latent tint by starting a new line without specifying its colour."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe import HOSTS, digest, environment, save
from stripes import installed


def row(shape, change):
    line = {'plain': '', 'single': '\x1b[4m', 'curly': '\x1b[4:3m'}[shape]
    red = '\x1b[58:2::255:0:0m'
    reset = {'untreated': '', 'before': '', 'keep': '', '59': '\x1b[59m',
             '24': '\x1b[24m', 'full': '\x1b[0m\x1b[33m'}[change]
    prefix = red+'A'+line if change == 'before' else 'A'+line+('' if change == 'untreated' else red)
    return ('P[\x1b[33m'+prefix+'WW'+reset+'XX\x1b[36m'+line+'WW\x1b[24mZ\x1b[0m]END').encode().hex()


def controls():
    for host in HOSTS:
        yield dict(host=host, shape='plain', change='untreated', emitted=row('plain', 'untreated'))
        for shape in ('single', 'curly'):
            for change in ('untreated', 'before', 'keep', '59', '24', 'full'):
                yield dict(host=host, shape=shape, change=change, emitted=row(shape, change))


if __name__ == '__main__':
    if len(sys.argv) == 2:
        save(sys.argv[1], dict(question='Q03.1', method='M03.4', recorder=digest(__file__),
                               **environment()), controls())
    else:
        installed(*sys.argv[1:], name='tint', method='M03.4')
