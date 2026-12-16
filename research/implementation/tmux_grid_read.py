"""M02.3. Interpret the receiving grid independently of routing advice."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import ROOT, digest, require, same_json

URI = 'https://synthetic.invalid/id'
SERVER = '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0'
LABEL = b'[\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\there\x1b]8;;\x1b\\]END'
FRAME = (b'\x1b[1;1H'+LABEL+b'\x1b[5;1HREADY\x1bPtmux;'+
         (b'\x1b[3;1H'+LABEL).replace(b'\x1b', b'\x1b\x1b')+b'\x1b\\\x1b[7;1HFINISH')
# The collector paints only at column one. Reject cursor motions outside this fixture.
TOKEN = re.compile(rb'\x1b\]8;([^;\x1b]*);([^\x1b]*)\x1b\\|\x1b\[(\d+);1H|'
                   rb'\x1b\[\?[\d;]+[hl]|\x1b\[1;24r|\x1b\[m|\x1b\(B|([ -~])')


def spans(raw):
    '''Derive OSC scope, independently of the widget and the expected label boundaries.'''
    line, column, offset, target = 0, 0, 0, None
    text, links, ids = {}, {}, []
    while offset < len(raw):
        match = TOKEN.match(raw, offset)
        require(match is not None, 'unexpected operation')
        params, uri, position, char = match.groups()
        if position is not None:
            line, column = int(position)-1, 0
        elif uri is not None:
            target = uri.decode() if uri else None
            if target:
                ids.extend(token[3:] for token in params.decode().split(':') if token.startswith('id='))
        elif char:
            # [LAW:verifiable-goals] The comparison relies on separate rows. Reject overwriting a control.
            require(column == len(text.get(line, b'')), 'overwritten label')
            text[line] = text.get(line, b'')+char
            column += 1
            links.setdefault(line, []).append(target)
        elif match.group() == b'\x1b[1;24r':
            line, column = 0, 0
        offset = match.end()
    require(text.pop(4, None) == b'READY' and text.pop(6, None) == b'FINISH', 'plain controls')
    require(set(text) <= {0, 2} and all(label in (b'[there]END', b'[]END') for label in text.values()),
            'broken adjacent label')
    painted = {i: links[i][:7] for i in text if text[i] == b'[there]END'}
    # [LAW:domain-language] A missing label can leave both brackets and the plain controls intact.
    scope = target is None and all(uri is None for i, cells in links.items()
                                   for uri in cells[7 if i in painted else 0:])
    return painted, ids, scope, len(painted) == len(text)


def read(data):
    require(data['method'] == 'M02.3' and data['question'] == 'Q02.1' and 'failure' not in data, 'method')
    paths = ['implementation/tmux_grid.py', 'clients.py', 'foundations/transport/grid.mjs', 'display/package-lock.json']
    instruments = {p: digest(ROOT/p) for p in paths}
    # [LAW:verifiable-goals] E86 predates moving the teardown registration before PID lookup (49746b2).
    original = {**instruments, paths[0]: '7a93b3e8f72091539ab65e77f0b81d028069960a72b5dedbd9c5c84299735315'}
    require(data['instruments'] in (instruments, original), 'instruments')
    require(data['version'] == 'tmux 3.8a' and data['binary'] == SERVER and data['frame'] == FRAME.hex(), 'build')
    require({r['description_sha256'] for r in data['rows']} ==
            {'9bf1d9f75886134b6a7d94d31ce14684fa2b3d8a9156debc9be85709d9f88b39'}, 'description changed')
    expected = [(request, setting) for request in ('', 'hyperlinks') for setting in ('off', 'on')]
    require([(r['request'], r['setting']) for r in data['rows']] == expected, 'treatments')
    for row in data['rows']:
        control = row['before']
        require(control == row['after'] and control['visible'] == '1|1' and
                control['option'] == row['setting'], 'client readback')
        term, width, height, features = control['client'].split('|')
        require((term, width, height) == ('xterm-256color', '80', '24') and
                re.fullmatch('[a-zA-Z0-9_-]+(,[a-zA-Z0-9_-]+)*', features) and
                ('hyperlinks' in features.split(',')) == bool(row['request']), 'feature control')
        require(row['pane']['pane_term'] == 'xterm-256color' and row['ack']['sent'] == data['frame'] and
                row['observed']['elapsed_ns'] > 0 and row['startup']['elapsed_ns'] > 0, 'stimulus')
        require(row['writer']['restored'] is True and row['teardown']['restored'] is True and
                same_json(row['teardown']['exit'], 0) and row['server_exited'] is True, 'cleanup')
        raw = bytes.fromhex(row['observed']['hex'])
        require(b'READY\x1b[7;1HFINISH' in raw, 'plain controls')
        grid = row['parser']['grid']
        require(grid['size'] == [80, 24] and grid['cursor'] == [6, 6], 'final position')
        labels = {label['row']: label for label in grid['labels']}
        require(all(type(item['row']) is int and type(item['col']) is int for item in grid['labels']), 'coordinates')
        require(len(labels) == len(grid['labels']) and set(labels) <= {0, 2}, 'unexpected label')
        # [LAW:verifiable-goals] Inspect both brackets and every target cell. ID is not part of the destination.
        targets = []
        for index in [0, 2]:
            if index not in labels:
                targets.append('absent')
                continue
            cells = labels[index]['links']
            require(labels[index]['col'] == 0 and len(cells) == 7, 'cell window')
            targets.append('plain' if cells == [None]*7 else
                           'linked' if cells == [None]+[URI]*5+[None] else 'different')
        painted, ids, scope, complete = spans(raw)
        require(painted == {n: label['links'] for n, label in labels.items()}, 'byte and cell disagreement')
        yield dict(native=targets[0], wrapped=targets[1], ids=ids,
                   scope_intact=scope, exact_bytes=scope and complete and 'different' not in targets)


if __name__ == '__main__':
    for row in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(row)
