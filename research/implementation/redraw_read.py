"""Follow each operation through the recipient and next prompt."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import inspect, load, replay, require, same_json
from interaction_read import screens


def read(record, name='E140'):
    if name == 'E142':
        cases = inspect(record, name, 'D14.1.md', 'slot', '0.40.0', 'Q14.1', 'M14.6b')
        require(set(cases) == {'control','forced','occupied','unknown','free'} and
                cases['control']['parent']['cursor'] == [1, 0], 'slot control')
        checks = {}
        for variant, row in cases.items():
            require(row['disposed'] and row['initial']['lines'][:2] == ['HISTORY','MAIN'] and
                    row['initial']['cursor'] == [3, 2], 'parent')
            switch = variant in ('free', 'forced')
            checks[variant+'/screen'] = row['frame']['screen'] == ('alternate' if switch else 'normal')
            checks[variant+'/history'] = row['final']['lines'] == row['initial']['lines']
            checks[variant+'/restore'] = row['parent']['cursor'] == ([3, 2] if switch else [1, 0])
            checks[variant+'/reply'] = row['parent']['reply'] == ('\x1b[3;4R' if switch else '\x1b[1;2R')
            checks[variant+'/reason'] = row['reason'] == {'free':'pair.available','unknown':'save.unknown'}.get(variant,'save.enabled')
        return checks
    cases = inspect(record, name, 'D14.1.md', 'redraw', '0.40.0', 'Q14.1', 'M14.6')
    values = record['descriptions']['xterm-256color']
    require(all(isinstance(values[k], str) and values[k] for k in
                'cup cuu cud cuf cub el ed smcup rmcup sc rc civis cnorm u6 u7'.split()), 'description')
    prior = screens(load('E59'))
    require(not prior['omit']['restored'] and prior['cancel']['restored'], 'omission control')
    draws = {'normal', 'cancel', 'hidden', 'hiddenCancel', 'noShow'}
    require(set(cases) == draws | {'missing', 'blocked', 'inherited', 'pipe', 'occupied'}, 'variants')
    checks = {}
    for variant, trial in cases.items():
        prefix = variant+'/'
        before, after = trial['initial'], trial['final']
        parent = variant == 'inherited'
        hidden = variant.startswith('hidden')
        require(before['lines'] == (['', '', '   PARENT', '', '', ''] if parent else
                ['HISTORY', 'MAIN', '', '', '', '', '']) and before['cursor'] == ([9, 2] if parent else [3, 2])
                and before['screen'] == ('alternate' if parent else 'normal') and before['hidden'] is hidden
                and before['painted'] is not hidden and trial['disposed'] is True, 'initial state or disposal')
        stable = ('cursor', 'hidden', 'painted', 'screen', 'base', 'lines', 'dom')
        checks[prefix+'inspect'] = trial['inspected']['bytes'] == '' and all(
            same_json(before[k], trial['inspected'][k]) for k in stable)
        checks[prefix+'restore'] = all(same_json(before[k], after[k]) for k in stable)
        checks[prefix+'handoff'] = trial['next']['dom'][2] == ('   PARENTNEXT' if parent else '   NEXT')
        checks[prefix+'order'] = before['ms'] <= trial['inspected']['ms'] <= after['ms'] <= trial['next']['ms']
        if variant not in draws:
            field = 'save' if variant == 'occupied' else 'alternate'
            expected = {'pipe': 'sink.noninteractive', 'inherited': 'initial.enabled',
                        'occupied': 'initial.enabled'}.get(variant, 'restore.unavailable')
            checks[prefix+'declined'] = 'enter' not in trial and trial[field] == expected and not after['bytes']
            continue
        checks[prefix+'entry'] = trial['alternate'] == 'pair.available' and trial['enter']['screen'] == 'alternate'
        checks[prefix+'motion'] = trial['enter']['cursor'] == [3, 1] and trial['move']['cursor'] == [7, 3]
        checks[prefix+'query'] = trial['query'] == 'u7' and trial['move']['reply'] == '\x1b[4;8R'
        checks[prefix+'save'] = trial['saved']['cursor'] == [8, 3] and trial['saved']['dom'][3] == '      BC'
        checks[prefix+'line'] = trial['line']['dom'] == ['X', '  A', '', '', '', '']
        marker = trial['marker']
        checks[prefix+'display'] = marker['screen'] == 'alternate' and marker['dom'] == ['X', 'ALT', '', '', '', '']
        checks[prefix+'visibility'] = all(trial[key]['hidden'] is (variant != 'noShow') and
            trial[key]['painted'] is (variant == 'noShow') for key in ['enter','move','saved','line','marker'])
        checks[prefix+'ownership'] = (values['cnorm'] in after['bytes']) == (not hidden and variant != 'noShow')
        checks[prefix+'interruption'] = trial.get('interrupted', False) is (variant in ('cancel', 'hiddenCancel'))
    return checks


if __name__ == '__main__':
    replay(read, ['E140','E141','E142'])
