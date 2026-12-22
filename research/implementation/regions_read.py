"""Compare each editor step with the recipient, including history outside the viewport."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import HERE, ROOT, inspect, load, replay, require, same_json, digest


def compare(key, data, frames, pane, pilot):
    origin = key == 'origin'
    initial = [1, 3] if key == 'inherited' else [0, 5]
    entered = key not in ('inherited', 'blocked')
    edge = entered and key != 'interrupted'
    index = pilot and entered and key != 'down'
    prior = ['HISTORY']
    history = prior + (['A'] if pane and index else [])
    body = ['HEADER','A','B','C','D','FOOTER']
    checks = {}

    def screen(step, cursor, margins, prefix):
        row = data[step]
        if pane:
            require(row['grid'] == [16, 6] and row['ns'] > 0, 'pane')
        else:
            require(row['painted'] and row['bytes'] == frames.get(step, 'NEXT') and
                    row['screen'] == 'normal' and not row['reply'] and row['ms'] >= 0, 'paint')
            checks[step+'/dom'] = row['dom'] == body
        return (row['origin'] is origin and row['wrap'] is True and row['cursor'] == cursor and
                row['region'] == margins and row['base'] == len(prefix) and row['lines'] == prefix + body)

    require(screen('initial', [0, 2], initial, prior), 'initial state')
    if pane:
        require(data['pane_term'] == 'xterm-256color' and all(data[k] is True for k in
                ('exited','removed','restored')), 'shell handoff')
    else:
        require(data['disposed'] is True, 'disposal')
    checks['steps'] = ('moved' in data) == entered and ('edge' in data) == edge == ('printable' in data)
    if entered:
        body[1:5] = ['', 'A', 'B', 'C'] if key == 'down' else ['B', 'C', 'D', '']
        checks['scroll'] = screen('moved', [0, 4 if index else 1], [1, 4], history)
    if edge:
        body[2] = body[2].ljust(15) + '|'
        checks['edge'] = screen('edge', [16, 2], [1, 4], history)
        body[3] = 'Z'
        checks['printable'] = screen('printable', [1, 3], [1, 4], history)
    checks['restore'] = screen('final', [0, 2], initial, history)
    body[2] = 'NEXT' + body[2][4:]
    checks['next'] = screen('next', [4, 2], initial, history)
    return checks


def read(record, name='E145'):
    if name == 'E144':
        files = [HERE/'delete_line.py', ROOT/'clients.py', HERE/'region_pane.py', ROOT/'evidence/E143.json']
        require(record['tools'] == {p.name:digest(p) for p in files} and record['tmux'] == 'tmux 3.8a'
                and (record['question'], record['method']) == ('Q14.1', 'M14.7b'), 'delete control')
        original = load('E143')['result']['cases']['up']['pane']['frames']
        require(record['frames'] == {**original, 'moved':'\x1b7\x1b[2;5r\x1b[2;1H\x1b[M'}, 'changed treatment')
        return compare('up', record['result'], record['frames'], True, False)
    pilot = name == 'E143'
    helpers = ['region_pane.py','../clients.py']
    if not pilot:
        helpers.append('regions.mjs')
    cases = inspect(record, name, 'D14.1a.md', 'regions' if pilot else 'confined',
                    '0.41.0', 'Q14.1', 'M14.7' if pilot else 'M14.7b', helpers=helpers)
    values = record['descriptions']['xterm-256color']
    required = {'sc':'\x1b7', 'rc':'\x1b8', 'cup':'\x1b[%i%p1%d;%p2%dH',
                'csr':'\x1b[%i%p1%d;%p2%dr', 'ri':'\x1bM', 'ind':'\n'}
    if not pilot:
        required['dl1'] = '\x1b[M'
    require(required.items() <= values.items(), 'declared controls')
    keys = {'up','down','origin','interrupted','inherited','blocked'}
    require(set(cases) == keys | {'version'} and cases['version'] == 'tmux 3.8a', 'variants')
    checks = {}
    for key in sorted(keys):
        case = cases[key]
        require(same_json(case['direct'], case['pane']), 'paired frames')
        action = case['direct']['action']
        frames = case['direct']['frames']
        if key in ('inherited','blocked'):
            checks[key] = action['kind'] == 'decline' and action['status'] == 'unavailable' and frames['final'] == ''
        else:
            index = pilot and key != 'down'
            offset = int(key == 'origin')
            row = (5 if index else 2) - offset
            move = values['ind' if index else 'ri' if key == 'down' else 'dl1']
            checks[key] = (action == dict(kind='confine', top=2, bottom=5, row=row, offset=offset,
                                          direction='down' if key == 'down' else 'up', reset=dict(top=1,bottom=6))
                           and frames['moved'] == values['sc'] + f'\x1b[2;5r\x1b[{row};1H' + move
                           and frames['final'] == '\x1b[1;6r' + values['rc'])
        for path in ('observed', 'server'):
            outcomes = compare(key, case[path], frames, path == 'server', pilot)
            checks.update({key+'/'+path+'/'+k:v for k,v in outcomes.items()})
    return checks


if __name__ == '__main__':
    replay(read, ['E143','E144','E145','E146'])
