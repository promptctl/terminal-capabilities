"""M14.8b. Read the recipient, shell and pipeline independently of the planner."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import inspect, load, require, replay

TEXT = '! 中Ω https://a'
BODY = '! \x1b[1m\x1b]8;;https://a\x1b\\中Ω\x1b]8;;\x1b\\\x1b[22m https://a'
BASE = ['HISTORY','HEADER','A','B','C','D','FOOTER']
MOVED = ['HISTORY','HEADER','B','C','D',TEXT,'FOOTER']
ALT = [TEXT,'','','','','']
SCROLL = dict(kind='confine', top=2, bottom=5, row=2, offset=0, direction='up', reset=dict(top=1,bottom=6))
PARTIAL = dict(kind='partial', scroll=SCROLL, paint=5)


def screen(row, lines, cursor, region=(0,5), alternate=False):
    if 'ns' in row:
        require(row['grid'] == [16,6] and row['ns'] > 0, 'pane grid')
    else:
        require(row['painted'] and not row['hidden'] and row['ms'] >= 0, 'paint')
        if row['screen'] != ('alternate' if alternate else 'normal') or row['dom'] != lines[-6:]:
            return False
    return (row['cursor'] == cursor and row['lines'] == lines and row['base'] == len(lines)-6
            and row['region'] == list(region) and row['wrap'] and not row['origin'])


def check_frame(steps, action, columns=16, theme='neutral', stale=False):
    plan = steps['plan']
    checks = {'plan': plan == dict(index=1, text=TEXT, action=action, columns=columns, theme=theme,
        width=dict(action='fit', cells=15), glyph=dict(kind='ascii',text='!',cause='text.decode'),
        open=['bold'],link='use',foreground=None)}
    require(steps['ns'] > 0, 'time')
    checks['current'] = steps['current'] is not stale
    if not stale:
        require(steps['visibleNs'] >= steps['ns'], 'paint time')
    if action['kind'] == 'append':
        checks['append'] = (steps['painted'] and 'enter' not in steps and steps['append']['bytes'] == BODY+'\r\n'
                            and screen(steps['append'], ['HISTORY', *ALT], [0,1]))
        return checks
    full = action['kind'] == 'full'
    enter = steps['enter']
    checks['enter'] = (enter['bytes'] == '\x1b[?1049h' and screen(enter, ['']*6,[0,2],alternate=True)
        if full else enter['bytes'] == '\x1b7\x1b[2;5r' and screen(enter,BASE,[0,0],(1,4)))
    checks['leave'] = (steps['leave']['bytes'] == ('\x1b[?1049l' if full else '\x1b[r\x1b8')
                       and screen(steps['leave'], BASE if full or stale else MOVED, [0,2]))
    if stale:
        checks['cancel'] = (not steps['painted'] and 'paint' not in steps and 'visibleNs' not in steps
                            and screen(steps['changed'],BASE,[0,0]))
        return checks
    row = steps['paint']
    checks['output'] = row['bytes'] == ('\x1b[1;1H\x1b[J' if full else '\x1b[2;1H\x1b[M\x1b[5;1H\x1b[K')+BODY
    checks['paint'] = (steps['interrupted'] and screen(row,ALT,[15,0],alternate=True) if full else
                       steps['painted'] and screen(row,MOVED,[15,4],(1,4)))
    label = steps['label']
    checks['copy'] = label['selected'] == label['copied'] == TEXT
    cells = label['cells']
    checks['label'] = len(cells) == columns and ''.join(c[0] for c in cells) == TEXT
    checks['width'] = [c[1] for c in cells] == [1,1,2,0]+[1]*(columns-4)
    checks['links'] = all(c[2] is (2 <= i <= 4) and c[3] == -1 and
                          c[4] == ('https://a' if 2 <= i <= 4 else None) for i,c in enumerate(cells))
    return checks


def read(record, name='E149'):
    encoder = 'd14/before/renderer.mjs' if name == 'E149' else '../../examples/renderer.mjs'
    cases = inspect(record, name, 'D14.2.md', 'frames', '0.43.0', 'Q14.1','M14.8b',
        helpers=(encoder,'../../examples/run.mjs','../../test/probe-host.mjs',
                 'region_pane.py','../clients.py'))
    require(cases['version'] == 'tmux 3.8a' and record['descriptions']['xterm-256color'] == dict(
        cup='\x1b[%i%p1%d;%p2%dH',el='\x1b[K',ed='\x1b[J',sc='\x1b7',rc='\x1b8',csr='\x1b[%i%p1%d;%p2%dr',
        dl1='\x1b[M',ri='\x1bM',smcup='\x1b[?1049h',rmcup='\x1b[?1049l'), 'declarations')
    checks = {'pipeline': cases['pipeline'] == dict(out='{"ok":false}\n',err=TEXT+'\r\n',exit=0)}
    for key,action in [('plain',PARTIAL),('resize',PARTIAL),('interrupted',{'kind':'full'})]:
        case = cases[key]
        require(screen(case['initial'],BASE,[0,2]) and case['calibration']['cursor'] == [3,0]
                and case['calibration']['dom'][0] == '中Ω', 'initial state')
        require(case['disposed'] is True and case['leftover'] == '', 'cleanup')
        for part,ok in check_frame(case['first'],action,stale=key=='resize').items():
            checks[key+'/'+part] = ok
        lines = (MOVED if key == 'plain' else ['HISTORY',*ALT] if key == 'resize' else BASE).copy()
        y = 1 if key == 'resize' else 2
        lines[1+y] = 'NEXT'
        checks[key+'/next'] = screen(case['next'],lines,[4,y])
    resize = cases['resize']
    checks['alias'] = resize['alias'] == 'decline'
    checks['theme'] = (resize['before'] == [0,0,0,255]*9 and resize['after'] == [255]*36
        and resize['query']['bytes'] == '\x1b]11;?\x07' and resize['query']['reply'] == '\x1b]11;rgb:ffff/ffff/ffff\x1b\\'
        and resize['applied'] is True)
    for part,ok in check_frame(resize['fresh'],PARTIAL,20,'light').items():
        checks['fresh/'+part] = ok
    for part,ok in check_frame(resize['missing'],dict(kind='append',reason='formatter.strip'),20).items():
        checks['missing/'+part] = ok
    shell = cases['interrupted']['shell']
    require(shell['pane_term'] == 'xterm-256color' and screen(shell['initial'],BASE,[0,2]) and
            all(shell[k] for k in ('restored','removed','exited')), 'shell controls')
    checks['shell/paint'] = screen(shell['paint'], ['HISTORY', *ALT],[15,0])
    checks['shell/recover'] = screen(shell['leave'],BASE,[0,2]) and screen(shell['next'],lines,[4,2])
    return checks


if __name__ == '__main__':
    replay(read, ['E149','E150'])
