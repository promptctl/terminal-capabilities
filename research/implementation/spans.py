"""M03.5. Controlled strokes and an installed renderer using its own encoder."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe import HOSTS, digest, environment, save
from stripes import installed


def cases():
    uri = 'https://example.org'
    for host in HOSTS:
        for name, fg, line, linked, red in [
            ('plain', '', '', False, False), ('link', '', '', True, False),
            ('basic', '33', '', False, False), ('indexed', '38;5;226', '', False, False),
            ('single', '38;5;226', '4', False, False),
            ('linked', '38;5;226', '4', True, False),
            ('curly', '38;5;226', '4:3', True, False),
            ('tint', '38;5;226', '4:3', True, True)]:
            sgr = ''.join('\x1b['+s+'m' for s in (fg, line, '58:2::255:0:0' if red else '') if s)
            label = '\x1b]8;;'+uri+'\x1b\\there\x1b]8;;\x1b\\' if linked else 'there'
            output = 'P['+sgr+label+('\x1b[0m' if sgr else '')+']('+uri+')[\x1b[36m\x1b[4mWW\x1b[0m]END'
            yield dict(host=host, name=name, emitted=output.encode().hex())


if __name__ == '__main__':
    if len(sys.argv) == 2:
        save(sys.argv[1], dict(question='Q03.1', method='M03.5', recorder=digest(__file__),
                               **environment()), cases())
    else:
        installed(*sys.argv[1:], name='spans', method='M03.5')
