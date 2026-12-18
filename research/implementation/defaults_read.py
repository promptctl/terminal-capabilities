"""Q01.3. Compare the private server, independent display observations and installed decisions."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import inputs, digest, HERE, ROOT, load, report, require, same_json
from foundations.colour.read import compare

FG, BG = 'fg=#e8d8c8', 'bg=#123456'
STYLES = ['default',FG,BG,FG+','+BG,FG+',bg=#abcdef']
MISSING = dict(status='unknown', reason='missing')


def measured(record):
    require((record['question'], record['method']) == ('Q01.3','M01.3') and
            record['recorder'] == digest(HERE/'pane_defaults.py') and
            record['harness'] == digest(ROOT/'foundations/surface.py'), 'instruments')
    for style, row in zip(STYLES, record['rows'], strict=True):
        require(row['style'] == style and row['facts'] == ['3.8a','0',style,style] and
                row['exit'] == '0' and row['removed'] is True and 'error' not in row, 'server')
        child = row['child']
        require(child['term'] == 'tmux-256color' and child['size'] == [80,24] and
                child['restored'] is child['foreground'] is True, 'restoration')
        for key, sent in [('start', b'\x1b[3;7H\x1b[6n'),('end',b'\x1b[6n')]:
            require(child[key]['sent'] == sent.hex() and child[key]['reply'] == b'\x1b[3;7R'.hex(), 'cursor')
        pair = []
        for n in ('10','11'):
            step = child[n]
            prefix = b'\x1b]'+n.encode()+b';'
            require(step['end_ns'] >= 150000000 and step['sent'] == (prefix+b'?\x07').hex(), 'window')
            answer = bytes.fromhex(step['reply'])
            if not answer:
                pair.append(None)
                continue
            match = re.fullmatch(re.escape(prefix)+rb'rgb:([a-fA-F0-9]{1,4}/[a-fA-F0-9]{1,4}/[a-fA-F0-9]{1,4})(?:\x07|\x1b\\)',answer)
            require(match, 'reply')
            pair.append(match[1].decode().split('/'))
        yield style, pair


def expected(name, responder, pair):
    elapsed = 0
    outcomes = []
    values = []
    host = name == 'host'
    for rgb in pair:
        if not host:
            outcomes.append(dict(kind='reply' if rgb else 'timeout', applied=bool(rgb)))
        if not rgb:
            values.append(MISSING)
            elapsed += 150
            continue
        sample = dict(status='reported', source='declared' if host else 'probe', rgb=rgb, bits=[4*len(c) for c in rgb])
        if not host:
            sample.update(timing=dict(sentAt=elapsed, receivedAt=elapsed+7))
        values.append(sample)
        elapsed += 7
    before, current = [], []
    for at in range(1 if name == 'direct' else 2):
        header = dict(scope=dict(target='out',generation=3,recipient=name), generation=3, at=at)
        blank = dict(**header, foreground=MISSING, background=MISSING)
        before.append(blank)
        if at == responder:
            current.append(dict(**header, foreground=values[0], background=values[1]))
        elif responder is None and at == 0:
            unknown = dict(status='unknown', reason='unattributed')
            current.append(dict(**header, foreground=unknown, background=unknown))
        else:
            current.append(blank)
    return dict(name=name, **({} if responder is None else dict(responder=responder)),
                requests=[] if host else ['1b5d31303b3f07','1b5d31313b3f07'],
                outcomes=outcomes, before=before, current=current, after=before, status='closed')


def read(panes, kitty, cases):
    checks, predictions = {}, []
    for style,pair in measured(panes):
        # [LAW:verifiable-goals] A valid changed reply challenges the setting claim independently of its use.
        for key,value in zip(('fg','bg'), pair, strict=True):
            match = re.search(key+'=#(......)', style)
            configured = [s*2 for s in re.findall('..',match[1])] if match else None
            checks[style+'/'+key] = value == configured
        predictions.append(expected(style, 0, pair))
    for route, steps in compare(kitty).items():
        pair = [[f'{c:04x}' for c in steps[0][key]] for key in ('fg','bg')]
        for at in ([0] if route == 'direct' else [None,0,1]):
            predictions.append(expected('direct' if route == 'direct' else 'layered', at, pair))
    predictions.append(expected('host', 1, [['F','a0','dEf'],None]))
    for i,(case,want) in enumerate(zip(cases, predictions, strict=True)):
        checks['installed/'+str(i)] = same_json(case, want)
    return checks


def replay(trial):
    raw = inputs(trial,'Q01.3','M01.3','defaults',['evidence/E111.json','foundations/colour/E36.json'],
                 '0.31.0','D6.1.md')
    return read(*raw, trial['cases'])


if __name__ == '__main__':
    report(replay(load('E112')))
