"""Compare installed choices with observed grids. No terminal or detection library required."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import load, digest, require, report, HERE, ROOT
from geometry_read import read as markers
from position_read import read as positions


def read(record):
    require(record['method'] == 'M16.5' and record['questions'] == ['Q16.1', 'Q16.2'], 'method')
    sources = [HERE/'grids.mjs', HERE/'grids.py', ROOT/'evidence/E58b.json']
    require(record['digests'] == {p.name: digest(p) for p in sources}, 'stimulus')
    require(record['package'] == '0.36.0' and record['node'] == 'v26.15.0' and
            record['archive'] in (HERE/'D7.1.md').read_text() and len(record['archive']) == 64, 'receipt')
    visible = [s['marker'] for s in markers(load('E58b'))]
    edge = positions(load('E51'))
    checks = {'next printable': all(row[3] == [6, 2] and row[5] == [8, 2] for row in edge.values())}
    require([r['pipe'] for r in record['runs']] == [False, True], 'writers')
    last = 0
    for run in record['runs']:
        require(last < run['start'] < run['closed'] and run['exit'] == 0 and run['unchanged'], 'cleanup')
        last = run['closed']
        require(run['sizes'] == [[71, 19], [53, 14]], 'kernel sizes')
        result = run['result']
        label = 'pipe' if run['pipe'] else 'tty'
        checks[label + '/passive'] = run['wire'] == ['', ''] and run['stdout'] == ''
        checks[label + '/stderr'] = dimensions(result['stderr']) == run['sizes'][1]
        checks[label + '/stdout'] = (unknown(result['stdout'], 'redirected') if run['pipe']
                                    else dimensions(result['stdout']) == run['sizes'][0])
        checks[label + '/widget'] = [dimensions(g) for g in result['grids']] == visible
        checks[label + '/withheld'] = unknown(result['withheld'], 'missing')
    return checks


def dimensions(result):
    return [result.get('columns'), result.get('rows')]


def unknown(result, reason):
    return dimensions(result) == [None, None] and result['cells'] == {'reason': reason}


if __name__ == '__main__':
    report(read(load('E128')))
