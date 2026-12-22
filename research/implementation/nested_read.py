"""Independent comparisons for Q03.1, M03.6. Cells and visible crops are separate outcomes."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe_read import observations, installed, digest, load, require, ROOT, HERE, HOSTS
from session_records import report

LABEL = 'P[BbFfIiVvSsOo|ABCD|abcd'
URI = 'https://example.org'
MARKS = ['bold','faint','italic','inverse','strike','overline']


def crop(pixels, index):
    width = len(pixels)//(25*4)
    return b''.join(pixels[(row*width+round(index*13.2)+2)*4:(row*width+round((index+1)*13.2)-2)*4]
                    for row in range(25))


def stimulus(kind, host, lost):
    def sgr(n):
        return f'\x1b[{n}m'
    def link(ch):
        return '\x1b]8;;'+URI+'\x1b\\'+ch+'\x1b]8;;\x1b\\' if host != 'screen' else ch
    if kind == 'plain':
        return LABEL+']END'
    raw = kind == 'probe'
    text = 'P['
    for op,ch,on,off in zip(MARKS, 'BFIVSO', (1,2,3,7,9,53), (22,22,23,27,29,55), strict=True):
        text += (sgr(on)+ch+sgr(off) if raw or op not in lost else ch)+ch.lower()
    for outer,inner,a,b,c,d in [(1,2,*'ABCD'),(2,1,*'abcd')]:
        text += '|'+sgr(outer)+a+sgr(inner)+(b if raw else link(b))+sgr(22)
        text += (c+sgr(outer) if raw else sgr(outer)+c)+d+sgr(22)
    return text+('' if raw else ' '+URI)+']END'


def read(data, name='E148'):
    raw = name == 'E147'
    require(data['instrument'] == digest(ROOT/'display/flags.mjs') and data['recorder'] == digest(HERE/'nested.py')
            and (data['question'], data['method']) == ('Q03.1','M03.6'), 'instruments')
    if not raw:
        installed(data, 'D14.1b.md', '0.42.0', 'nested.mjs', 'nested.py', 'M03.6', heading='Package checks '+name)
    names = [(host,kind) for host in HOSTS for kind in ('plain','probe')] if raw else [
        *((host,'installed') for host in HOSTS), ('direct','missing')]
    label = LABEL+('' if raw else ' '+URI)+']END'
    rows = observations(data, [host for host,_ in names], label, chrome='159.0.8154.113')
    parser = data['parser']
    require(parser['engine'] == '6.0.0' and parser['disposed'] == len(names), 'parser')
    checks = {}
    for (row, cells, pixels), flags, (host,kind) in zip(rows, parser['results'], names, strict=True):
        require(row['name'] == kind and flags['frame'] == row['frame_hex'] and
                flags['text'] == label and len(flags['flags']) == len(label), 'frame')
        expected = [[] for _ in label]
        if kind == 'plain':
            require(bytes.fromhex(row['emitted']).decode() == stimulus(kind, host, set()), 'plain request')
            require(flags['flags'] == expected and all(not c[1] and not c[5] for c in cells), 'plain')
            baseline = pixels
            continue
        lost = {'overline'} if host != 'direct' else set()
        if host == 'screen':
            lost.update(['italic','strike'])
        if kind == 'missing':
            lost.add('strike')
        key = host+'/'+kind+'/'
        require(bytes.fromhex(row['emitted']).decode() == stimulus(kind, host, lost), 'request')
        for i,mark in enumerate(MARKS):
            if mark not in lost:
                expected[2+i*2] = [mark]
            if raw and host == 'screen' and mark == 'italic':
                expected[6] = ['inverse']
        for start,outer in [(15,'bold'), (20,'faint')]:
            expected[start:start+4] = [[outer], ['bold','faint'], [] if raw else [outer], [outer]]
        checks[key+'cells'] = flags['flags'] == expected
        checks[key+'inverse'] = [cell[1] for cell in cells] == ['inverse' in marks for marks in expected]
        linked = not raw and host != 'screen'
        checks[key+'links'] = [cell[5] for cell in cells] == [
            URI if linked and i in (16,21) else None for i in range(len(label))]
        if raw:
            checks[key+'ink'] = [crop(pixels, i) != crop(baseline, i) for i in range(2,14,2)] == [
                bool(expected[i]) for i in range(2,14,2)]
            checks[key+'after22'] = all(crop(pixels,i) == crop(baseline,i) for i in (17,22))
        else:
            require(row['ns'] > 0 and row['colour'] == 'never', 'caller')
            plans = row['plans']
            checks[key+'onsets'] = [p['open'] for p in plans] == [
                *expected[2:14:2], ['bold'],['faint'],['faint'],['bold']]
            checks[key+'cleanup'] = [p['close'] for p in plans] == [
                *[([] if m in lost else ['intensity.reset' if i < 2 else m+'.reset'])
                  for i,m in enumerate(MARKS)], ['intensity.reset'], ['intensity.reset','bold'],
                ['intensity.reset'], ['intensity.reset','faint']]
            if kind == 'missing':
                checks[key+'reason'] = plans[4]['omitted'] == [
                    {'attribute':'strike','reason':'strike.reset.unavailable'}]
            checks[key+'colour'] = all(cell[4] == -1 for cell in cells)
            checks[key+'plan'] = row['linked'] is linked
    return checks


if __name__ == '__main__':
    report({name+'/'+key:value for name in ('E147','E148') for key,value in read(load(name), name).items()})
