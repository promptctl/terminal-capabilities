"""M18.4. Check the custom value independently of the consumer's recommendation."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import digest, HERE, ROOT, inputs, load, report, require, same_json
from palette_read import read as earlier
from foundations.observe import children
from foundations.colour.read import reply

QUERY = b'\x1b]4;67;?\x1b\\'
CUSTOM = '1212/3434/5656'
PREVIEW = 'abab/cdcd/efef'


def measured(previous, live):
    require(previous['method'] == 'M18.2' and live['method'] == 'M18.4' and
            live['question'] == previous['question'] == 'Q18.2', 'question')
    for field in ('build','binary_sha256','tmux','profile','harness_sha256','arch','system'):
        require(live[field] == previous[field], field)
    require(live['harness_sha256'] == digest(ROOT/'foundations/surface.py') and
            live['recorder_sha256'] == digest(HERE/'entry_restore.py') and
            previous['recorder_sha256'] == digest(HERE/'palette.py'), 'instruments')
    old = earlier(previous)
    observations = {}
    for route, row in children(live):
        require(reply(row['warmup'], b'\x1b[3;7H\x1b[6n') == reply(row['end'], b'\x1b[6n')
                == b'\x1b[3;7R' and row['reason'] == 'controlled interruption', 'cursor or interruption')
        steps = row['steps']
        require(list(steps) == ['initial','custom','changed','popped','preview','recovered','restored'], 'order')

        def value(name, change=b''):
            raw = reply(steps[name], change + QUERY)
            match = re.fullmatch(rb'\x1b\]4;67;rgb:([\da-fA-F]{4}/[\da-fA-F]{4}/[\da-fA-F]{4})(?:\x07|\x1b\\)', raw)
            require(match and steps[name]['end_ns'] >= 300_000_000, 'palette response')
            return match[1].decode()

        def saved(channels):
            return b'\x1b]4;67;rgb:' + channels.encode() + b'\x1b\\'

        initial = value('initial')
        require(old[route]['initial'] == 'rgb:'+initial and initial not in (CUSTOM, PREVIEW) and
                value('custom', b'\x1b]4;67;#123456\x1b\\') == CUSTOM, 'custom baseline')
        require(value('changed', b'\x1b]30001\x1b\\\x1b]4;67;#abcdef\x1b\\') == PREVIEW and
                value('preview', b'\x1b]4;67;#abcdef\x1b\\') == PREVIEW, 'distinct previews')
        popped = value('popped', b'\x1b]30101\x1b\\')
        recovered = value('recovered', saved(CUSTOM))
        require(value('restored', saved(initial)) == initial, 'cleanup')
        observations[route] = dict(pop=popped, recovery=recovered, reset=old[route]['reset'],
                                   earlier=old[route]['popped'], initial=initial)
    return observations


def read(previous, live, cases):
    checks = {}
    results = measured(previous, live)
    for route, values in results.items():
        expected = CUSTOM if route == 'direct' else PREVIEW
        checks[route+'/stack'] = values['pop'] == expected and values['earlier'] == 'rgb:'+expected
        checks[route+'/reset'] = values['reset'] == 'rgb:'+values['initial']
        checks[route+'/restore'] = values['recovery'] == CUSTOM
    arms = ['lookup','measured','ungranted','unbound','late','deny']
    for (route, arm), case in zip([(r,a) for r in results for a in arms], cases, strict=True):
        require((case['recipient'],case['arm']) == (route,arm), 'treatment')
        label = route+'/'+arm+'/'
        sent = arm != 'deny'
        answered = sent and arm != 'late'
        scope = dict(target='child',recipient=route,generation=1)
        original = dict(scope=scope,index=67,rgb=CUSTOM.split('/')) if answered and arm != 'unbound' else None
        leftover = b'\x1b]4;68;rgb:1/2/3\x07' if sent else b''
        if arm == 'late':
            leftover += bytes.fromhex(previous['runs'][route]['child']['steps']['custom']['reply'])
        checks[label+'bytes'] = case['sent'] == ([QUERY.hex()] if sent else []) and case['returned'] == leftover.hex()
        checks[label+'result'] = (case['applied'] is answered and case['late'] is (arm == 'late') and
            case['outcome'] == ('reply' if answered else 'timeout' if sent else 'skipped'))
        checks[label+'entry'] = same_json(case.get('original'),original) and case['first'] == 'skip'
        calibrated = arm != 'lookup'
        values = results[route]
        pair = values['pop'] == CUSTOM
        restored = values['recovery'] == CUSTOM
        trial = dict(mutation=True, stack=pair, restore=restored) if calibrated else None
        checks[label+'evidence'] = (same_json(case.get('measured'),trial) and
            case['mutation'] == ('supported' if calibrated else 'unknown'))
        action = case['action']
        if arm == 'measured' and restored:
            checks[label+'plan'] = same_json(action,dict(kind='restore',original=original))
        else:
            stack = pair and calibrated and arm != 'ungranted'
            checks[label+'plan'] = action['kind'] == ('stack' if stack else 'skip')
    return checks


def replay(trial):
    raw = inputs(trial, 'Q18.2','M18.4','entries',
        ['evidence/E55.json','evidence/E114.json'],'0.33.0','D6.3.md')
    return read(*raw, trial['cases'])


def layered(trial):
    live, = inputs(trial, 'Q18.2','M18.5','layered',['evidence/E114.json'],'0.33.0','D6.3.md')
    measured(load('E55'), live)
    checks = {}
    for (handling,binding,at), row in zip([('answered',None,0),('native',1,1),('native',None,None)],
                                           trial['cases'], strict=True):
        require(row['handles'] == {'palette.query':handling,'palette.set':'native'} and
                row.get('responder') == binding, 'answer point')
        key = f'layer/{at}/'
        checks[key+'query'] = row['requests'] == [QUERY.hex()] and row['applied'] is True
        checks[key+'write'] = row['at'] == 1 and row['action']['kind'] == 'skip'
        current = row.get('current')
        checks[key+'current'] = current is None if at is None else (current and
            current['responder'] == current['at'] == at and current['reply'] ==
            dict(kind='palette',index=67,rgb=CUSTOM.split('/')))
        scope = dict(target='child',recipient='display',generation=1)
        expected = dict(scope=scope,index=67,rgb=CUSTOM.split('/')) if at == 1 else None
        checks[key+'original'] = same_json(row.get('original'),expected)
    return checks


if __name__ == '__main__':
    if '--live-only' in sys.argv:
        print(measured(load('E55'), load('E114')))
    else:
        report({**{'first/'+k:v for k,v in replay(load('E115')).items()},
                **replay(load('E115b')), **layered(load('E115c'))})
