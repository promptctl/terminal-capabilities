"""Q18.1. Compare installed variant changes with the calibrated references and the host lifecycle."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from defaults_read import compare, measured
from interaction_read import frames
from session_records import inputs, load, report, require, same_json


def read(kitty, sync, panes, cases):
    checks = {}
    for route, observations in frames(sync).items():
        for i, row in enumerate(observations):
            checks[f'{route}/frame/{i}'] = row['open_ink'] == 0 and row['closed_ink'] > 0
    # [LAW:verifiable-goals] Identify light and dark by separate extreme reference patches.
    for route, samples in compare(kitty).items():
        for i, sample in enumerate(samples):
            require(max(sample['plain']) < 64 and min(sample['reverse']) > 180, 'calibration')
            require(sample['fg'] == [0xe8e8,0xd8d8,0xc8c8] and sample['bg'] == [0x1111,0x2222,0x3333],
                    'default control')
            checks[f'{route}/patch/{i}'] = sample['target'] == sample['reverse' if i == 1 else 'plain']
    require(list(measured(panes))[-1][1][1] == ['abab','cdcd','efef'], 'pane')
    late = kitty['runs']['direct']['child']['steps'][0]['11']['reply']
    treatments = [('current', True)]+[(c,a) for c in ('theme','suspend','replace') for a in (True,False)]
    for (change,accepted), case in zip(treatments, cases, strict=True):
        require(case['change'] == change and case['accepted'] is accepted, 'treatment')
        key = f'{change}/{accepted}/'
        current = change == 'current'
        first = ['light','neutral']
        sibling = 'light' if change in ('current','theme') else 'neutral'
        checks[key+'initial'] = case['initial'] == first
        checks[key+'surfaces'] = case['next'] == [sibling, 'dark' if current else 'neutral']
        checks[key+'redraw'] = case['frames'] == [[0,'light'],[1,'neutral']]+([[1,'dark']] if current else [])
        checks[key+'ordering'] = case['denied'] == 'open-frame' and case['joined'] == 'pending'
        checks[key+'writes'] = case['writes'] == [dict(kind='colour',selector=n) for n in ([11,10] if current else [11])]
        checks[key+'attachment'] = case['generation'] == (2 if change == 'replace' else 1) and case['applied'] is current
        checks[key+'input'] = case['returned'] == ('' if accepted else late) and case['outcome'] == (
            'reply' if accepted else 'retired')
        checks[key+'transparent'] = case['composite'] == 'neutral'
        reference = [dict(kind='current', variant='dark', reason='background'),
                     dict(kind='probe', variant='light', reason='foreground')]
        checks[key+'reference'] = same_json(case['references'], reference+reference[:1] if current else [])
    return checks


def replay(trial):
    records = inputs(trial, 'Q18.1','M18.3','theme',
        ['foundations/colour/E36.json','evidence/E60.json','evidence/E111.json'],'0.32.0','D6.2.md')
    return read(*records, trial['cases'])


if __name__ == '__main__':
    original = replay(load('E113'))
    report({**{'original/'+k: v for k,v in original.items()}, **replay(load('E113b'))})
