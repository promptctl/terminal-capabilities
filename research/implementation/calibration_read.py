"""Derive advances from raw terminal coordinates, then compare the installed predictions."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import same_json, HERE, ROOT, digest, inputs, load, require, report
from advance_read import position, children


def observed(record):
    fixed = record['method'] == 'M09.3c'
    settled = fixed or record['method'] == 'M09.3b'
    source = 'margin_fixed.py' if fixed else 'margin_settled.py' if settled else 'margin.py'
    require(record['method'] in ('M09.3', 'M09.3b', 'M09.3c') and record['question'] == 'Q09.1'
            and record['recorder_sha256'] == digest(HERE/source)
            and record['harness_sha256'] == digest(ROOT/'foundations/surface.py')
            and record['build'].startswith('kitty 0.51.1 ') and record['tmux'] == 'tmux 3.8a', 'provenance')
    rows = {}
    for path, row in children(record):
        if fixed:
            require(row['settled'] == digest(HERE/'margin_settled.py') and row['resize'] == []
                    and row['final_size'] == [80, 24], 'changed grid')
        if settled:
            require(row['stimulus'] == digest(HERE/'margin.py') and row['settle_ns'] >= 1_500_000_000, 'settling')
        for key in ['start', 'end']:
            require(position(row[key], '\x1b[3;7H') == [3, 7], 'position control')
        samples = []
        for text, probe in zip(['x', '中', 'e\u0301'], row['calibrate'], strict=True):
            cursor = position(probe, '\x1b[5;1H' + text)
            require(cursor and cursor[0] == 5, 'calibration')
            samples.append(dict(text=text, cells=cursor[1]-1))
        require(samples[0]['cells'] == 1, 'ASCII')
        cases = {}
        matrix = [(s, c) for s in ['a\u0308', '·', '🇫🇷', '👩‍🔬', 'A中a\u0308'] for c in (1, 80)]
        for (text, column), trial in zip(matrix, row['samples'], strict=True):
            require((trial['text'], trial['column']) == (text, column), 'subject')
            move = f'\x1b[2J\x1b[5;{column}H{text}'
            joined = position(trial['joined'], move+'Y')
            cursor = position(trial['separate'], move)
            split = position(trial['sentinel'], 'Y')
            require(joined and cursor and split, 'missing reply')
            if column == 1:
                require(joined[0] == cursor[0] == split[0] == 5, 'wrapped interior')
            cases[text, column] = (joined, cursor, split)
        rows[path] = samples, cases
    return rows


def read(record):
    raw, = inputs(record, 'Q09.1', 'M09.3b', 'calibration', ['evidence/E130b.json'],
                  '0.37.0', 'D7.2.md', dispatcher=False)
    checks = {}
    original = observed(raw)
    controlled = observed(load('E132'))
    for path, (samples, cases) in controlled.items():
        require(same_json(samples, original[path][0]), 'calibration changed')
        result = record['cases'][path]
        require(same_json(result['samples'], samples), 'calibration supplied to consumer')
        checks[path+'/scope'] = result['valid'] is True and all(result[k] is False for k in ('font','revision','narrower'))
        checks[path+'/model'] = result['providers'] == [dict(name='clusters', version='18.0')]
        for ((text, column), (joined, cursor, split)), prediction in zip(cases.items(), result['predictions'], strict=True):
            key = f'{path}/{text}/{column}'
            require((prediction['text'], prediction['column']) == (text, column), 'prediction scope')
            advance = cases[text, 1][0][1] - 2
            checks[key+'/position'] = joined == split
            if column == 1:
                checks[key+'/advance'] = cursor[1]-1 == advance
            action = 'fit' if column == 1 else 'edge' if advance == 1 else 'reflow'
            checks[key+'/model'] = same_json(prediction.get('cells'), advance) and prediction['action'] == action
    checks['flag/direct'] = controlled['direct'][1]['🇫🇷', 80][0] == [6, 6]
    checks['flag/tmux'] = controlled['tmux'][1]['🇫🇷', 80][0] == [6, 2]
    return checks


if __name__ == '__main__':
    report({(name, k): ok for name in ('E131', 'E133') for k, ok in read(load(name)).items()})
