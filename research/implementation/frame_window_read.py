"""Offline M22.3 checks for First paint and the next probe window."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import inspect, load, require, report, same_json
from interaction_read import frames

def read(record, name='E154c'):
    cases = inspect(record, name, 'D8.3.md', 'frame_window', '0.46.0', 'Q22.1', 'M22.3', sources=["evidence/E60.json"])
    control = frames(load('E60'))
    require(len(cases['routes']) == 4 and cases['disposed'] is True, 'complete')
    require(cases['baseline'] == [0,0] and cases['marked'][1] == 0, 'blank')
    t, a = cases['events'], cases['outcome']['timing']
    checks = {
        'first': cases['initial'] == 'unsynchronised' and cases['visible']['dom'][0] == 'READY'
                 and cases['marked'][0] > 0,
        'order': t['submit'] < t['observed'] < a['sentAt'] <= t['commit'] < t['received']
                 <= t['feed'] <= a['receivedAt'],
        'reply': cases['reply'] == '\x1b[?2026;2$y' and cases['update'] == 'pair'
                 and cases['outcome']['reply']['status'] == 'reset',
        'draw': [w['dom'][0] for w in cases['writes']] == ['READY','READY','DONE']
                and [w['bytes'] for w in cases['writes']] == ['\x1b[?2026h','\rDONE ','\x1b[?2026l'],
        'input': t['inside'] == 'open-frame' and cases['keys'] == [120,121] and cases['timers'] == 0
    }
    for path, trials in control.items():
        for index, trial in enumerate(trials):
            require(trial['pre'] == 2 and trial['before'] == 1 and not trial['open_ink']
                    and trial['closed_ink'] == 985, 'pixel control')
            row, = [r for r in cases['routes'] if r['path'] == path and r['interrupted'] is bool(index)]
            pair = ['open','close'] if index else ['open','draw','close']
            checks[path+str(index)] = \
                row['update'] == ('pair' if path == 'direct' else 'unsynchronised') and \
                row['inherited'] == 'preserve' and row['actions'] == (
                pair if path == 'direct' else [])
    return checks

if __name__ == '__main__':
    require(all(read(load('E154'), 'E154').values()), 'original')
    require(all(read(load('E154b'), 'E154b').values()), 'revised')
    report(read(load('E154c')))
