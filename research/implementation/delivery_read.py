"""Verify the installed decisions against independent terminal records."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery import FILES
from session_records import inputs, load, report, require
from link_records import ROOT
from layers_read import setup, LINKS, URI, stimulus
from tmux_grid_read import read as features
from activation_read import read as activation
from read_clients import summary


def compare(cases, grid, wire, paired, clicks, returns):
    rows = list(features(grid))
    require(len(rows) == 4 and all(row['exact_bytes'] for row in rows), 'tmux feature controls')
    observed = list(setup(wire))
    cell = lambda i: observed[i][1]['seen']['grid']['labels']
    shot = lambda i: observed[i][1]['sent']['sent']
    require(len(observed) == 20, 'isolated PTY controls')
    require(len(paired['trials'][-1]['members']) == 2, 'paired membership')
    checked = activation((ROOT/'evidence/E79b.json').read_bytes(), clicks)
    require(set(checked) == {'direct-A', 'tmux-A', 'tmux-B'}, 'mixed audience control')
    events = summary(returns, (ROOT/'evidence/E04.json').read_bytes())
    require(any('FORWARD' in row for row in events), 'forwarded query control')
    expected = {
        'native': {'kind':'common', 'encoding':'native'},
        'homogeneous': {'kind':'common', 'encoding':'wrapped', 'wrappers':['tmux']},
        'mixed': {'kind':'common', 'encoding':'text'},
        'missing': {'kind':'decline'}, 'query': {'kind':'decline'},
        'duplicate': {'kind':'common', 'encoding':'text'},
        'exact': {'kind':'common', 'encoding':'wrapped', 'wrappers':['tmux','screen']},
        'short': {'kind':'common', 'encoding':'text'}
    }
    wraps = lambda i, kind: {'index':i, 'encoding':'wrapped', 'wrappers':[kind]}
    expected.update(private={'kind':'private', 'writes':[wraps(100,'tmux'), {'index':101,'encoding':'native'}]},
                    separate={'kind':'private', 'writes':[wraps(100,'tmux'), wraps(101,'screen')]},
                    blocked={'kind':'private', 'writes':[wraps(100,'tmux')]})
    require(set(cases) == set(expected), 'missing installed arm')
    checks = {name: cases[name]['action'] == decision for name, decision in expected.items()}
    good = lambda i: cell(i) == [dict(row=0, col=0, links=LINKS)]
    bare = stimulus([], 'bel')[0].hex()
    plain = ('[there]END ' + URI).encode().hex()
    for arm, bytes_sent in [('native',[bare]), ('mixed',[plain]), ('duplicate',[plain]), ('short',[plain]),
                            ('private',[shot(5),bare]), ('blocked',[shot(5)])]:
        checks[arm+' emitted bytes'] = cases[arm]['bytes'] == bytes_sent
    checks['native receiver'] = rows[2]['native'] == rows[3]['native'] == 'linked' and good(4)
    checks['shared wrapper receiver'] = rows[1]['wrapped'] == rows[3]['wrapped'] == 'linked' and (
        cases['homogeneous']['bytes'] == [shot(5)] and good(5))
    checks['mixed receiver'] = all(checked[arm]['app']['silent'] == 5 and checked[arm]['app']['ink']['address'] == len(URI)
                                    for arm in ('tmux-A', 'tmux-B'))
    checks['distinct private bytes'] = cases['separate']['bytes'] == [shot(5),shot(9)] and good(5) and good(9)
    checks['exact and overflow'] = (cases['exact']['bytes'] == [shot(13)] and good(13) and
        len(bytes.fromhex(shot(13))) == stimulus(['tmux','screen'],'bel')[1][0] and
        cases['short']['members'][0]['wrapper'] == 'size-limit')
    checks['formatter exclusion'] = cases['blocked']['reasons'] == ['private.partial'] and (
        [m['included'] for m in cases['blocked']['members']] == [True,False]) and (
        cases['blocked']['members'][1]['reason'] == 'formatter.strip')
    checks['no writes on uncertainty'] = (cases['query']['reasons'] == ['return.ambiguous'] and
        cases['missing']['reasons'] == ['audience.unknown'] and
        not cases['query']['bytes'] and not cases['missing']['bytes'])
    checks['local identities stay local'] = all('private-seat' not in case['publicReport'] and
        'private-output' not in case['publicReport'] and 'writes' not in case['publicReport'] for case in cases.values())
    return checks


def read(record):
    controlled = inputs(record, 'Q08.1','M08.6b','delivery', FILES,'0.51.0','D9.2.md', dispatcher=False)
    return compare(record['cases'], *controlled)


if __name__ == '__main__':
    report(read(load('E160c')))
