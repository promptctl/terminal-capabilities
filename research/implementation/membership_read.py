"""Replay the installed watcher and the independent two-receiver observation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from activation_read import read as activation
from connection_read import read as dashboard
from membership import FILES
from read_clients import summary
from session_records import HERE, ROOT, digest, inputs, load, report, require

URI = 'https://example.org/study'
PLOT = b'\x1b[H\x1b[2J[there]END ' + URI.encode()
LINK = b'\x1b[H\x1b[2J[\x1b]8;;' + URI.encode() + b'\x07there\x1b]8;;\x07]END'
REPLY = '\x1b[?2004;2$y'
GRID = [80,24]


def compare(record, *, labelled=True):
    require(record['observer'] == digest(HERE/'membership-observer.mjs') and record['engine'] == '6.0.0' and
        record['disconnected'] is True and record['closed'] is True and record['errors'] == [], 'browser exit')
    result = record['result']
    require(result['cleanup'] == [True,True,True] and result['observed']['grid'] == GRID, 'receiver control')
    checks = {}
    for phase, encoding, data, urls in [('before','text',PLOT,[[]]*7),
                                       ('after','native',LINK,[[]]+[[URI]]*5+[[]])]:
        shot = result[phase]
        require(len(shot['receivers']) == 2 and all(row['grid'] == GRID for row in shot['receivers']), 'paired grid')
        checks[phase + ' action'] = shot['action'] == {'kind':'common','encoding':encoding}
        checks[phase + ' recipients'] = all(row['targets'] == urls and
            row['text'] == ('[there]END' + (' ' + URI if encoding == 'text' else '')) and
            row['hex'] == data.hex() and row['reply'] == '' for row in shot['receivers'])
    checks['query and old report'] = result['query'] == b'\x1b[?2004$p'.hex() and result['observed']['reply'] == REPLY
    checks['replacement withdrew old state'] = (result['beforeState'] == dict(generation=1,cells=GRID,keyboard=5,screen=80,link='fallback') and
        result['afterState'] == dict(generation=2,cells=GRID,keyboard=None,screen=None,link='use') and
        result['expired'] == dict(applied=False,outcome='retired'))
    checks['unaffected reading'] = result['unaffected'] == dict(identity=True,seen=['reset'],reply='reset')
    checks['partial inventory'] = result['missing'] == 'audience.unknown' and result['retained'] == 'attached'
    expected = [[REPLY.encode().hex(),None], ['7a',None],
        [b'\x1b[200~'.hex(),'paste-start'], [b'NEXT\x1b[201~'.hex(),'paste-end']]
    checks['successor input'] = result['successor'] == ([['C', *parts] for parts in expected] if labelled else expected)
    if labelled:
        shot = result['privateOutput']
        require(len(shot['receivers']) == 2 and all(row['grid'] == GRID for row in shot['receivers']), 'private grid')
        a, b = shot['receivers']
        checks['private actions'] = shot['action'] == dict(kind='private',
            writes=[dict(index=0,encoding='native'),dict(index=1,encoding='text')])
        checks['private recipients'] = (a['targets'] == [[]]+[[URI]]*5+[[]] and b['targets'] == [[]]*7 and
            a['hex'] == LINK.hex() and b['hex'] == PLOT.hex())
        checks['departed write owner'] = result['retired'] == [dict(owner='B',when='C')]
    checks['no stale cleanup on wire'] = result['afterWrites'] == 1 and result['timers'] == [0,0]
    checks['settings change'] = result['settings'] == dict(generation=3,action={'kind':'common','encoding':'text'})
    checks['detach and reconnect'] = result['detached'] == 'suspended' and result['reconnected'] == dict(state='attached',generation=4)
    checks['affected subscription'] = result['seenB'][:3] == ['fallback','use','fallback'] and result['seenB'][-1] == 'use'
    checks['watch changed'] = [d.get('encoding',d['kind']) for d in result['decisions'] if d == {'kind':'decline'} or
        d == {'kind':'common','encoding':'native'}][:2] == ['decline','native']
    return checks


def read(record):
    _, clicks, _, replacement, transport = inputs(record,'Q30.1','M30.7b','membership',FILES,
                                                   '0.52.0','D9.3.md',dispatcher=False)
    prior = activation((ROOT/'evidence/E79b.json').read_bytes(),clicks)
    require(prior['tmux-A']['reference']['exact'] == 5 and prior['tmux-B']['reference']['silent'] == 5,
            'real mixed terminal control')
    require(all(dashboard(replacement).values()), 'prior late reply control')
    require(any('fresh C' in row for row in summary(transport, (ROOT/'evidence/E04.json').read_bytes())), 'prior replace control')
    return compare(record['cases'])


if __name__ == '__main__':
    report(read(load('E161b')))
