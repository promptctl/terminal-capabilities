"""Q32.1. Score readback, indexed patches and the installed decisions independently."""
from itertools import product
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import digest, HERE, ROOT, load, inputs, report, require, same_json
from entries_read import measured, QUERY, CUSTOM, PREVIEW
from foundations.colour.read import reply, colour
from foundations.observe import children, stripe

PARENT = 'c8c8/5050/6060'
DEFAULTS = ['1111/2222/3333','e8e8/d8d8/c8c8']
REFS = DEFAULTS+[CUSTOM,PREVIEW,PARENT]
SCHEDULE = list(product((False,True),('none','different','same'),(False,True)))+[(True,'withheld',False)]


def delta(a,b):
    require(len(a) == len(b) == 3 and all(type(v) is int and 0 <= v <= 255 for v in a+b),'channels')
    return max(abs(i-j) for i,j in zip(a,b))


def frame(stage, ordinal, geometry):
    data = stage['control']
    raw = bytes.fromhex(data['sent'])
    cue = b'\x1b[0m\x1b[2J\x1b[H\x1b[48;2;0;240;32m          \x1b[0m\r\n'
    codes = ['0','7','48;5;67','38;5;67;7','0','48;2;17;34;51','48;2;232;216;200',
             '48;2;18;52;86','48;2;171;205;239','48;2;200;80;96']
    patches = ''.join('\x1b['+s+'m     \x1b[0m' for s in codes).encode()
    bits = f'{ordinal:06b}'
    serial = b''.join(b'\x1b[48;2;0;0;0m ' if bit=='0' else b'\x1b[48;2;255;255;255m ' for bit in bits)
    require(raw == cue+patches+serial+b'\x1b[0mAFTER\x1b[6n' and bytes.fromhex(data['reply']) == b'\x1b[2;62R'
            and data['end_ns'] >= 300_000_000, 'frame or cursor control')
    screen = stage['screen']
    w,h = stripe(screen,80)
    require(screen['stripe'] == geometry['stripe'] and screen['dimensions'] == geometry['dimensions']
            and screen['elapsed_ns'] > 0, 'geometry drift')
    for bit,rgb in zip(bits,screen['bits'],strict=True):
        require(delta(rgb,[255 if bit=='1' else 0]*3) <= 16,'stale frame')
    require(any(high-low > 50 for low,high in screen['text']), 'missing text')
    samples = screen['patches']
    require(len(samples) == 10,'patch count')
    for count,*rgb in samples:
        require(type(count) is int and 0 < count <= 5*w*h,'patch area')
        delta(rgb,rgb)
    reference = {}
    for key,(count,*rgb) in zip(REFS,samples[5:],strict=True):
        target = [int(x[:2],16) for x in key.split('/')]
        require(count == 5*w*h and delta(rgb,target) <= 16 and
                all(delta(rgb,other) > 20 for other in reference.values()),'RGB calibration')
        reference[key] = rgb
    require(samples[4] == samples[0],'reset neighbour')

    def matches(i,key):
        count,*rgb = samples[i]
        return count == 5*w*h and delta(rgb,reference[key]) <= 8
    return matches


def entry(sample, command):
    value = reply(sample,command+QUERY)
    match = re.fullmatch(rb'\x1b\]4;67;rgb:([\da-fA-F]{4}/[\da-fA-F]{4}/[\da-fA-F]{4})(?:\x1b\\|\x07)',value)
    require(sample['end_ns'] >= 300_000_000 and match,'entry framing')
    return match[1].decode()


def osc(value):
    return b'\x1b]4;67;'+value.encode()+b'\x1b\\'


def excluded(first, second):
    for version,run in [('M32.3',first),('M32.4',second)]:
        require(run['question'] == 'Q32.1' and run['method'] == version and 'failure' in run and
                list(run['runs']) == ['direct'], 'pilot scope')
        host = run['runs']['direct']
        require(host['host_exit'] == 0 and host['child']['restored'] and 'failure' in host['child'], 'pilot exit')
    a,b = (run['runs']['direct']['child'] for run in (first,second))
    require(a['control'].startswith('no reference stripe') and
            entry(a['repair'],osc('rgb:'+entry(a['factory'],b''))) == entry(a['factory'],b''), 'failed stripe')
    require(b['control'] == 'unrelated input excluded' and 'warmup' not in b and 'factory' not in b, 'failed startup')


def schedules(raw, calibration):
    require(raw['question'] == 'Q32.1' and raw['method'] == 'M32.5' and
            raw['recorder_sha256'] == digest(HERE/'paint.py') and
            raw['harness_sha256'] == digest(ROOT/'foundations/surface.py'),'instrument')
    for key in ('build','profile','binary_sha256','arch','system','tmux','harness_sha256'):
        require(raw[key] == calibration[key],key)
    for path,row in children(raw):
        require(row['kitten_sha256'] == '95fe880a10bb79a35598fd1bf85f00cc939d81f434f93ea1b25fe809e0620ca8'
                and reply(row['warmup'],b'\x1b[3;7H\x1b[6n') == b'\x1b[3;7R'
                and row['warmup']['end_ns'] >= 1_000_000_000, 'warmup')
        factory = entry(row['factory'],b'')
        require(factory == '5f5f/8787/afaf' and entry(row['repair'],osc('rgb:'+factory)) == factory,'fixture repair')
        for phase in ('start','end'):
            for selector in (10,11):
                require(row[phase][str(selector)]['end_ns'] >= 350_000_000 and
                        colour(row[phase],selector) is not None,'default response')
        for i, (treatment,case) in enumerate(zip(SCHEDULE,row['trials'],strict=True)):
            interrupt,parent,refuse = treatment
            require(case['interrupt'] is interrupt and case['parent'] == parent and case['refuse'] is refuse and
                    case['exit'] == ('interrupted' if interrupt else 'normal'), 'schedule')
            notified = parent in ('different','same')
            require(case['notified'] is notified and
                    list(case['stages']) == ['initial','preview','before','final'],'stages')
            attempted = b'' if notified else osc('rgb:'+CUSTOM)
            require(bytes.fromhex(case['attempt']) == attempted,'restore attempt')
            event = b'' if parent == 'none' else osc('#abcdef' if parent == 'same' else '#c85060')
            before = PARENT if parent in ('different','withheld') else PREVIEW
            final = before if notified or refuse else CUSTOM
            changes = (osc('#123456'),osc('#abcdef'),event,b'' if refuse else attempted)
            yield path,row,i,case,changes,(CUSTOM,PREVIEW,before,final)


def read(raw, calibration):
    checks = {}
    for path,row,i,case,changes,colours in schedules(raw,calibration):
        if i == 0:
            for phase in ('start','end'):
                for selector,expected in zip((11,10),DEFAULTS,strict=True):
                    checks[f'{path}/{phase}/{selector}'] = colour(row[phase],selector) == [
                        int(c,16) for c in expected.split('/')]
        stages = case['stages'].items()
        for j,((name,stage),change,expected) in enumerate(zip(stages,changes,colours,strict=True)):
            key = f'{path}/{i}/{name}/'
            observed = entry(stage['entry'],change)
            if j < 2:
                require(observed == expected,'baseline or preview')
            matches = frame(stage,4*i+j+1,row['ready'])
            checks[key+'readback'] = observed == expected
            checks[key+'default-bg'] = matches(0,DEFAULTS[0])
            checks[key+'default-fg'] = matches(1,DEFAULTS[1])
            checks[key+'index-bg'] = matches(2,expected)
            checks[key+'index-fg'] = matches(3,expected)
    return checks


def installed(raw, calibration, cases):
    checks = {}
    for (path,_,i,case,changes,_),result in zip(schedules(raw,calibration),cases,strict=True):
        key = f'{path}/{i}/'
        require(result['route'] == path and all(result[k] is case[k] for k in ('interrupt','notified','refuse')),
                'installed treatments')
        checks[key+'theme'] = [result[k] for k in ('first','normal','reverse')] == ['neutral','dark','light']
        checks[key+'query'] = result['requests'] == [QUERY.hex()]
        commands = [dict(kind='set',attempt=changes[1].hex(),delivered=changes[1].hex())]
        if case['attempt']:
            commands.append(dict(kind='restore',attempt=case['attempt'],delivered=changes[3].hex()))
        checks[key+'commands'] = same_json(result['commands'],commands)
        status = 'superseded' if case['notified'] else 'failed' if case['refuse'] else 'released'
        checks[key+'status'] = result['status'] == status
        scope = dict(target='child',generation=1,recipient=path)
        failed = dict(scope=scope,subject=dict(operation='palette.set',index=67),
                      reason='failed',outstanding='restore',original=dict(scope=scope,index=67,rgb=CUSTOM.split('/')))
        checks[key+'handoff'] = same_json(result['handoff'], [failed] if status == 'failed' else [])
    return checks


def replay(trial):
    calibration, raw = inputs(trial,'Q32.1','M32.5','paint_trial',
        ['evidence/E114.json','evidence/E117c.json'],'0.34.1','D6.5.md')
    return installed(raw,calibration,trial['cases'])


if __name__ == '__main__':
    excluded(load('E117'),load('E117b'))
    calibration = load('E114')
    measured(load('E55'),calibration)
    checks = read(load('E117c'),calibration)
    if '--live-only' not in sys.argv:
        checks.update(replay(load('E118')))
    report(checks)
