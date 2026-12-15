"""Check selection trials using only counts, policy, status and equality."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]


def require(test, message):
    if not test:
        raise ValueError(message)


def read(run):
    pane = run['method'] == 'M11.2'
    require(run['question'] == 'Q11.1' and (pane or run['method'] == 'M11.3'), 'method')
    source = 'pane_copy.py' if pane else 'private_selection.py'
    require(run['recorder'] == sha256((ROOT/'implementation'/source).read_bytes()).hexdigest(), 'recorder')
    rows = {}
    for t in run['trials']:
        require(t['ns'] > 0 and t['cleared'], 'cleanup')
        if pane:
            require(t['ready'] and t['control'] and t['empty'] and t['gone'] and t['removed']
                    and not t['initial_frames'], 'client')
            require(t['policy'] == t['setting'] and t['passing'] == (t['wrap'] or 'off')
                    and len(t['cap']) == 1 and ('(string)' if t['ms'] else '[missing]') in t['cap'][0], 'effective setting')
            require(len(t['targets']) == t['count'] and set(t['targets']) <= {'','c'}, 'frames')
            rows[t['policy'], t['ms'], t['origin'], t['wrap'], t['grant']] = t['buffer'], t['count'], t['changed']
        else:
            require(t['forwarded'] and not t['listeners'] and t['other_unchanged'], 'ownership')
            key = t['protocol'], t['target'], t['operation'], t['condition']
            require(t['attempted'] == (t['route'] == 'paired') and
                    (t['condition'] == 'withhold' or t['generated'] == len(t['statuses'])+t['late']), 'dispatch')
            require(t['payload'] == (run['limit']+int(t['condition'] == 'over') if t['operation'] == 'write' else None), 'length')
            statuses = tuple(t['statuses'])
            require(set(statuses) <= {'empty','seed','other','OK','DONE','EPERM','ENOSYS','EFBIG'}, 'response')
            rows[key] = t['changed'], statuses, t['late']
    if pane:
        expected = {(mode, ms, source, None, True) for mode in ('on','off','external')
                    for ms in (True,False) for source in ('app','tmux')}
        expected.update(('off',False,'app',wrap,grant) for wrap in ('off','on') for grant in (True,False))
        require(rows['on', True, 'app', None, True] == (True,1,True), 'copy control')
    else:
        expected = {(proto,target,op,cond) for proto in (52,5522) for target in ('clipboard','primary')
                    for op in ('read','write') for cond in ['allow','deny-read','deny-write','unavailable','filter','withhold']
                    + (['empty','cancel','unpaired'] if op == 'read' else ['over'])
                    + (['zellij-primary'] if proto == 52 and target == 'primary' else [])}
        for proto in (52,5522):
            require(rows[proto,'clipboard','write','allow'][0] and 'seed' in rows[proto,'clipboard','read','allow'][1],
                    'provider control')
    require(set(rows) == expected and len(rows) == len(run['trials']), 'matrix')
    return rows


if __name__ == '__main__':
    for path in sys.argv[1:]:
        for key, result in read(json.loads(Path(path).read_bytes())).items():
            print(key, result)
