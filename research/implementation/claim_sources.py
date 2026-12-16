"""M29.1. A record is addressed by its path and registration, even when labels collide."""
from hashlib import sha256
import json
import re

from identity_read import LINUX
from link_records import ROOT, digest, require, same_json

BUILDS = 'foundations/builds/'
STUDY = BUILDS+'study.md'
REGISTER = 'comparisons.md'
REPEAT = ('implementation/A3.md', '## Registered comparison')
LINUX_PATHS = {engine: path for path, engine in LINUX.items()}
CORRECTION = [(REGISTER, '## Q29.1 · M29.1')]


def build(name):
    return BUILDS+name+'.json'


def evidence(name):
    return 'evidence/'+name+'.json'


# [LAW:domain-language] Keep the original amendments and the later replications distinct.
def addresses():
    yield evidence('E09'), [(REGISTER, '## Q07.1 · M07.1')], ['sources.py']
    for name in ('E28', 'E28d'):
        sections = [(STUDY, '## M07.2'), (STUDY, '## M07.2 protocol amendment before collection')]
        yield build(name), sections+([REPEAT] if name == 'E28d' else []), [BUILDS+'read.py']
    for name in ('E28b', 'E28e'):
        sections = [(STUDY, '## M07.3 · Installed Alacritty comparison'), (STUDY, '### Recording path correction')]
        yield build(name), sections+([REPEAT] if name == 'E28e' else []), [BUILDS+'read.py']
    yield build('E28c'), [(STUDY, '## M07.4 · Native tmux hyperlink feature'),
                          (STUDY, '### M07.4 evaluation amendment')], [BUILDS+'read_native.py']
    yield evidence('E49c'), [(REGISTER, '## Q07.1 · M07.2'),
                             ('implementation/C1.1.md', '### M07.2 · Derive the comparison again from the transcript')], [
                                 'implementation/description_read.py']
    for path in LINUX:
        yield path, [('foundations/linux/study.md', '## M13.2')], ['foundations/linux/read.py']
    yield evidence('E85c'), [(REGISTER, '## Q07.1 · M07.5'), (REGISTER, '## Q07.1 · M07.5b')], ['implementation/identity_read.py']
    yield evidence('E86b'), [(REGISTER, '## Q02.1 · M02.3')], ['implementation/tmux_grid_read.py']
    yield evidence('E88'), CORRECTION, ['implementation/guard.py']
    for name in ('E88b', 'E89', 'E89b'):
        yield evidence(name), CORRECTION, ['implementation/tmux_links.py', 'implementation/withdrawals.py',
                                           'implementation/withdrawals.mjs',
                                           'implementation/withdrawals_read.py']


LOCATIONS = {path: (sections, readers) for path, sections, readers in addresses()}


def section(path, heading):
    parts = re.split(r'(?m)(?=^#+ )', (ROOT/path).read_text())
    text, = [part for part in parts if part.split('\n')[0] == heading]
    return dict(path=path, heading=heading, sha256=sha256(text.rstrip().encode()).hexdigest())


def binding(path, raw):
    sections, readers = LOCATIONS[path]
    return dict(path=path, sha256=sha256(raw).hexdigest(), registration=[section(*s) for s in sections],
                instruments={file: digest(ROOT/file) for file in readers})


def freeze(path):
    raw = (ROOT/path).read_bytes()
    data = json.loads(raw)
    return dict(question=data['question'], method=data['method'], revision=data.get('protocol_revision', data['method']),
                **binding(path, raw))


# [LAW:single-enforcer] Bind before decoding. A matching stem, question or method alone identifies no file.
def resolve(index, path, raw=None):
    pin = index['sources'][path]
    if raw is None:
        raw = (ROOT/path).read_bytes()
    actual = binding(path, raw)
    require(same_json({key: pin[key] for key in actual}, actual), 'binding mismatch '+path)
    data = json.loads(raw)
    require((pin['question'], pin['method'], pin['revision']) ==
            (data['question'], data['method'], data.get('protocol_revision', data['method'])), 'revision '+path)
    return data
