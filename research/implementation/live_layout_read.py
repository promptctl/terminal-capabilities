"""Compare caller events with the kernel, wire, mounted buffer and logical copy."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import HERE, digest, installed, load, require, same_json, report


def read(record):
    method = record['method']
    require(record['system'].startswith('macOS-27.3-') and record['node'] == 'v26.15.0', 'host')
    if method == 'M09.4c':
        require(record['launcher'] == digest(HERE/'live_layout_release.py') and
                record['questions'] == ['Q09.2', 'Q16.1'], 'release registration')
    else:
        require(method == 'M09.4b' and 'launcher' not in record, 'pilot registration')
    installed(record, 'Q09.2', method, 'live_layout', ['display/package-lock.json'], '0.38.0', 'D7.3.md')
    ui, tty = record['widget'], record['terminal']
    first, second = record['moments']
    require(record['start'] < first < second < record['closed'] and record['sizes'] == [[6, 20], [6, 14]]
            and record['unchanged'] is True, 'PTY controls')
    require(ui['engine'] == '6.0.0' and ui['chrome'].startswith('159.') and ui['errors'] == []
            and ui['closed'] is True and same_json(ui['setup'], dict(columns=20, rows=6,
                samples=[dict(text='x', cells=1), dict(text='中', cells=2)])), 'widget controls')
    require([(e['cols'], e['rows']) for e in ui['events']] == [(14, 6)] and
            [(ui[k]['cols'], ui[k]['rows']) for k in ('first', 'second', 'overflow')] == [(20, 6), (14, 6), (14, 6)]
            and ui['overflow']['last'] == '.' and ui['overflow']['next'] == '.....|', 'overflow control')
    checks = {'initial': tty['initial'] == 20, 'listeners': same_json(tty['counts'], [0, 0, 1, 0]),
              'handoff': tty['next'] == 'next line\n', 'wire': len(record['wire']) == 2 and record['tail'] == ''}
    overflow = ui['overflow']
    checks['overflow/clip'] = overflow['first'] == 'Aب12סZ........'
    checks['overflow/selection'] = overflow['selection'] == 'Aب12סZ'
    checks['overflow/copy'] = overflow['handled'] is True and overflow['copied'] == 'Aب12סZ'
    for path, trial in [('widget', ui), ('pty', tty)]:
        checks[path+'/retired'] = trial['retired'] == [] and trial['accepted'] is False
        checks[path+'/survivor'] = len(trial['frames']) == 2 and trial['columns'] == 14
    for i, (key, label) in enumerate([('first', 'Aب12סZ'), ('second', 'Qس34בK')]):
        row = ui[key]
        columns = record['sizes'][i][1]
        expected = label + '.' * (columns - 7) + '|'
        for path, trial in [('widget', ui), ('pty', tty)]:
            checks[path+'/'+key] = same_json(trial['frames'][i], dict(columns=columns, rows=6, row=expected,
                models=[dict(name='table', version='1')], advance=dict(cells=6, action='fit')))
        checks[key+'/wire'] = record['wire'][i] == expected.encode().hex()
        checks[key+'/sentinel'] = row['last'] == '|'
        checks[key+'/clip'] = row['first'] == expected and row['next'] == ''
        checks[key+'/selection'] = row['selection'] == label
        checks[key+'/copy'] = row['handled'] is True and row['copied'] == label
    return checks


if __name__ == '__main__':
    report({name+'/'+key: result for name in ['E134', 'E135'] for key, result in read(load(name)).items()})
