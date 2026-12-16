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
LINK = re.compile(rb'\[\x1b\]8;id=([^;\x1b]+);([^\x1b]+)\x1b\\there\x1b\]8;;\x1b\\\]END')


def read(data):
    require(data['method'] == 'M02.3' and data['question'] == 'Q02.1' and 'failure' not in data, 'method')
    paths = ['implementation/tmux_grid.py', 'clients.py', 'foundations/transport/grid.mjs', 'display/package-lock.json']
    require(data['instruments'] == {p: digest(ROOT/p) for p in paths}, 'instruments')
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
        # [LAW:verifiable-goals] A partial control label cannot count as an absent envelope.
        visible = re.sub(rb'\x1b(?:\[[?;0-9]*[a-zA-Z]|\(B|\]8;[^\x1b]*\x1b\\)', b'', raw)
        require(re.fullmatch(rb'(?:\[(?:there)?\]END){0,2}READYFINISH', visible), 'broken adjacent label')
        # The pane's native repaint and direct envelope may arrive in reverse order.
        positioned = re.split(rb'\x1b\[(\d+);1H', raw)
        chunks = [(0, positioned[0])] + [(int(row)-1, part)
                   for row, part in zip(positioned[1::2], positioned[2::2], strict=True)]
        painted = {}
        for row_number, part in chunks:
            if b']END' not in part:
                continue
            require(row_number not in painted, 'duplicate paint')
            if re.sub(rb'\x1b\]8;[^\x1b]*\x1b\\', b'', part).startswith(b'[]END'):
                continue
            match = LINK.match(part)
            require(match or part.startswith(b'[there]END'), 'unreadable label')
            painted[row_number] = [None]+[match.group(2).decode() if match else None]*5+[None]
        require(painted == {n: label['links'] for n, label in labels.items()}, 'byte and cell disagreement')
        encoded = LINK.findall(raw)
        yield dict(native=targets[0], wrapped=targets[1], ids=[s.decode() for s, _ in encoded],
                   exact_bytes=all(uri.decode() == URI for _, uri in encoded) and
                   len(encoded) == targets.count('linked') and raw.count(b']END') == len(labels))


if __name__ == '__main__':
    for row in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(row)
