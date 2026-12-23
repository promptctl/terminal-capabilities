"""M30.5. Compare a first-party reference with public npm decisions at the actual recipient."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopters_read as c8
from drawing_read import inspect, load, require, ROOT, report
from frames_read import BASE, MOVED, TEXT, BODY, PARTIAL, screen, read as frames
from regions_read import read as regions

SOURCES = ('E77','E78','E79','E79b','E143','E146','E150')
ENTRY = 'xterm-256color'
SEED = '\x1b[H\x1b[2J' + '\r\n'.join(BASE) + '\x1b[3;1H'
DESCRIPTION = dict(cup='\x1b[%i%p1%d;%p2%dH', el='\x1b[K', csr='\x1b[%i%p1%d;%p2%dr',
                   sc='\x1b7',rc='\x1b8',ind='\n',dl1='\x1b[M')
STATE = dict(origin='screen', buffer='main', margins=dict(top=1,bottom=6),saved='free',autoWrap=True,pendingWrap=False)


def controls():
    command = c8.command(load('E77'))
    schedules = c8.renderer(load('E78'))
    server = c8.server(load('E79'), ROOT/'evidence/E79b.json')
    return {
        'C8/report': len(command) == 12 and all(c['valid'] and c['human'] and c['passive'] for c in command),
        'C8/dispatcher': all(all(row.values()) for row in schedules.values()),
        'C8/server': all(server.values()),
        'E143/pane': all(regions(load('E143'),'E143').values()),
        'E146/pane': all(regions(load('E146'),'E146').values()),
        'E150/renderer': all(frames(load('E150'),'E150').values())}


def paired(row, caller, change):
    require(row['caller'] == caller and row['change'] == change, 'trial')
    expected = dict(sink='stderr', target=dict(output=dict(kind='browser',columns=16,rows=6),
        build=dict(product='xterm.js',version='6.0.0'),env=dict(TERM=ENTRY),path='direct',motion='always',
        terminfo=dict(term=ENTRY,origin='curses',status='found',values=DESCRIPTION),
        formatter={'margins.reset':'strip'} if change == 'filtered' else {}))
    if caller != 'ordinary':
        expected['screen'] = STATE
        if change != 'withheld':
            expected['samples'] = [dict(text='中Ω',cells=3)]
    require(row['inputs'] == expected and ('calibration' in row) == ('samples' in expected), 'inputs')
    if 'samples' in expected:
        sample = row['calibration']
        require(sample['bytes'] == '中Ω' and screen(sample,['中Ω','','','','',''],[3,0]), 'calibration')
    require(row['seed']['bytes'] == SEED and screen(row['seed'],BASE,[0,2]) and row['disposed'] is True, 'controls')
    # [LAW:verifiable-goals] A positioned marker could hide a displaced cursor.
    require(row['next']['bytes'] == 'NEXT', 'successor stimulus')
    require(0 < row['firstNs'] <= row['paintNs'] and row['hostNs'] > 0, 'timing')


def outcomes(row, caller, change):
    paired(row,caller,change)
    actual = row['seen']
    partial = caller != 'ordinary' and change in ('direct','stale')
    stale = change == 'stale'
    checks = {}
    require(('position' in row) == (not partial), 'append position')
    if partial:
        action = {'kind':'partial'} if caller == 'local' else PARTIAL
        move = '\x1b[5;1H\n' if caller == 'local' else '\x1b[2;1H\x1b[M\x1b[5;1H\x1b[K'
        sent = dict(enter='\x1b7\x1b[2;5r',paint=move+BODY,leave='\x1b[r\x1b8')
        checks['acquire'] = screen(actual['enter'],BASE,[0,0],(1,4))
        checks['rows'] = screen(actual['paint'],MOVED,[15,4],(1,4))
        bounds = (1,4) if stale else (0,5)
        checks['recovery'] = screen(actual['leave'],MOVED,[0,2],bounds)
        lines, y = MOVED.copy(), 2
    else:
        action = {'kind':'append'}
        if caller != 'local':
            action['reason'] = 'formatter.strip' if caller == 'host' and change == 'filtered' else 'width.unknown'
        sent = dict(append=BODY+'\r\n')
        require(screen(row['position'],BASE,[0,3]) and row['position']['bytes'] == '\x1b[4;1H', 'append position')
        bounds = (0,5)
        lines,y = BASE.copy(),4
        lines[y] = TEXT
        checks['rows'] = screen(actual['append'],lines,[0,y])
    lines[y+1] = 'NEXT'
    stages = [row[k] for k in ('calibration','seed','position') if k in row]
    stages.extend(actual[k] for k in sent)
    stages.append(row['next'])
    require(all(a['ms'] < b['ms'] for a,b in zip(stages,stages[1:])), 'observation order')
    require(all(stage['reply'] == '' for stage in stages), 'unexpected reply')
    checks['next'] = screen(row['next'],lines,[4,y],bounds)
    checks['decision'] = row['action'] == action
    checks['sender'] = row['sent'] == sent
    received = {**sent,'leave':'\x1b8'} if stale else sent
    checks['receiver'] = {k:v['bytes'] for k,v in actual.items()} == received
    result = row['label']
    checks['label'] = result['copy'] == result['selection'] == TEXT
    chars = [*'! 中','','Ω',*' https://a','']
    checks['cells'] = result['cells'] == [[ch,2 <= i <= 4,'https://a' if 2 <= i <= 4 else None]
                                          for i,ch in enumerate(chars)]
    return checks


def read(record):
    cases = inspect(record,'E151','D14.3.md','adoption','0.43.0','Q30.1','M30.5',
                    sources=['evidence/'+key+'.json' for key in SOURCES],helpers=('../../examples/renderer.mjs',))
    arms = {caller+'/'+change for caller in ('local','ordinary','host') for change in ('direct','filtered')}
    arms |= {'host/withheld','host/stale'}
    require(set(cases) == arms and record['descriptions'] == {ENTRY:DESCRIPTION}, 'matrix')
    require(sum(row['hostNs'] + row['paintNs'] for row in cases.values()) <= record['elapsed_ns'], 'trial duration')
    return {arm+'/'+key:value for arm in sorted(arms) for key,value in outcomes(cases[arm],*arm.split('/')).items()}


if __name__ == '__main__':
    comparison = load('E151')
    checks = {**controls(),**read(comparison)}
    print('Case, host input, first submission and acknowledged paint in ms')
    for arm, row in comparison['result']['cases'].items():
        print(arm, *(round(row[name]/1e6,3) for name in ('hostNs','firstNs','paintNs')))
    report(checks)
