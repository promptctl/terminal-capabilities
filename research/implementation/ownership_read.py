"""M32.1. Compare emitted bytes and recipient state with a separately specified host schedule."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import inputs, load, report, require, same_json
from entries_read import measured, CUSTOM, PREVIEW
from surfaces_read import titles, cursors

FILES = ['evidence/'+key+'.json' for key in ['E55','E114','E69','E70']]
SCOPE = dict(target='child',generation=1,recipient='direct')


def controls(old, live, windows, shapes):
    require(measured(old, live)['direct']['recovery'] == CUSTOM, 'saved write')
    pop, ignored = titles(windows)
    shell = windows['cases'][0]['rows'][3]
    require(pop['preview'][0] == 'preview' and shell['titleEvents'] == ['shell'] and
            shell['bytes'] == '\x1b]2;shell\x07' and pop['shell'][0] == ignored['pop'][0] == 'shell' and
            pop['pop'][0] == 'custom', 'shell overwritten')
    base = cursors(shapes)[0]
    rows = shapes['cases'][0]['rows']
    require(base['changed'] and base['restored'] and not base['reset_custom'] and
            '\x1b]12;#ff3030\x07' in rows[0]['request'] and rows[2]['request'] == '\x1b]12;#3060ff\x07',
            'cursor contrast')


def read(old, live, windows, shapes, cases):
    controls(old,live,windows,shapes)
    checks = {}
    matrix = [('palette.set',CUSTOM,PREVIEW,['owned','parent','same','unknown','failed','inherited']),
              ('title.set','custom','preview',['owned','partial','declined','parent']),
              ('cursor.colour','#ff3030','#3060ff',['owned']),
              ('cursor.shape','2','6',['inherited'])]
    schedule = [(op,before,preview,arm) for op,before,preview,arms in matrix for arm in arms]
    for (op,before,preview,arm), case in zip(schedule,cases,strict=True):
        require((case['operation'],case['original'],case['preview'],case['arm']) ==
                (op,before,preview,arm),'treatment')
        key = op+'/'+arm+'/'
        title = op == 'title.set'
        palette = op == 'palette.set'
        log = []

        def command(kind, raw, value, success=True):
            log.append(dict(kind=kind,bytes=raw if success else '',value=value,
                            result='written' if success else 'not-written'))

        def set_value(value):
            if title:
                return '\x1b]2;'+value+'\x07'
            if palette:
                return '\x1b]4;67;rgb:'+value+'\x1b\\'
            return '\x1b]12;'+value+'\x07'

        if title:
            command('push','\x1b[22;2t',before)
        if arm not in ('partial','inherited'):
            command('set',set_value(preview),before if arm == 'declined' else preview,arm != 'declined')
        final, status = before, 'released'
        if arm == 'inherited':
            status = 'appearance.inherited'
        elif arm in ('parent','same','unknown'):
            status = 'uncertain' if arm == 'unknown' else 'superseded'
            final = ('shell' if title else '4444/5555/6666') if arm == 'parent' else preview
            log.append(dict(kind='lost' if arm == 'unknown' else 'parent',value=final))
        elif title:
            command('pop','\x1b[23;2t',before)
        else:
            if arm == 'failed':
                final, status = preview, 'failed'
            command('restore',set_value(before),final,arm != 'failed')

        retained = title and arm == 'parent'
        debt = []
        if retained or arm in ('unknown','failed'):
            subject = dict(operation=op)
            item = dict(scope=SCOPE,subject=subject,outstanding='pop' if title else 'restore',reason=status)
            if palette:
                subject['index'] = 67
                item['original'] = dict(scope=SCOPE,index=67,rgb=CUSTOM.split('/'))
            debt.append(item)
        checks[key+'writes'] = same_json(case['log'], log)
        checks[key+'final'] = case['value'] == final and case['stack'] == ([before] if retained else [])
        checks[key+'status'] = case['status'] == status
        checks[key+'handoff'] = same_json(case['handoff'],debt)
    return checks


def replay(trial, name='ownership'):
    raw = inputs(trial,'Q32.1','M32.1',name,FILES,'0.34.0','D6.4.md',dispatcher=False)
    return read(*raw,trial['cases'])


def repair(trial):
    raw, = inputs(trial,'Q32.1','M32.2','repair',['evidence/E70.json'],'0.34.0','D6.4.md',dispatcher=False)
    require(cursors(raw)[0]['changed'], 'cursor contrast')
    row = trial['cases']
    require(row['initial'] == '#ff3030' and row['changed'] == '#3060ff','cursor baseline')
    receipt = dict(scope=SCOPE,subject=dict(operation='cursor.colour'),reason='failed',
                   outstanding='restore',savedValue='#ff3030')
    return dict(instructions=row['set'] == 'set' and row['restore'] == 'restore' and row['expected'] == '#ff3030',
                receipt=same_json(row['receipt'],receipt),
                blocked=row['blocked'] == row['stillBlocked'] == 'appearance.unresolved' and row['copied'] is False,
                repaired=row['repaired'] == '#ff3030' and row['resolved'] is True and row['again'] == 'change',
                repeated=row['repeated'] is False and row['remaining'] == [])


if __name__ == '__main__':
    prior = {name+'/'+k:v for name in ('E116','E116b')
             for k,v in replay(load(name),'ownership_v1').items()}
    prior.update({'E116c/'+k:v for k,v in repair(load('E116c')).items()})
    report({**prior, **replay(load('E116d')), **repair(load('E116e'))})
