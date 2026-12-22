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
    require(record['system'].startswith('macOS-27.3-arm64-'), 'platform')
    require(record['package'] == '0.36.0' and record['node'] == 'v26.15.0' and
            len(record['archive']) == 64 and any(
                line.startswith(f"Node {record['node']} passed") and
                f"The {record['package']} archive SHA-256 was `{record['archive']}`" in line
                for line in (HERE/'D7.1.md').read_text().splitlines()), 'receipt')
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
        checks[label + '/widget'] = [dimensions(g, 'widget') for g in result['grids']] == visible
        checks[label + '/withheld'] = unknown(result['withheld'], 'missing')
    return checks


def dimensions(result, target='writer'):
    pair = [result.get('columns'), result.get('rows')]
    expected = dict(source=target, value=dict(columns=pair[0], rows=pair[1]))
    return pair if result['target'] == target and result['cells'] == expected else None


def unknown(result, reason):
    return ('columns' not in result and 'rows' not in result and result['cells'] == {'reason': reason}
            and result['target'] == ('widget' if reason == 'missing' else 'writer'))


if __name__ == '__main__':
    report({(name, k): ok for name in ('E128', 'E129') for k, ok in read(load(name)).items()})
