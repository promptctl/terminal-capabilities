"""Offline M06.6 checks for One dispatcher through a reader change."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import inputs, load, require, report, same_json
from adopters_read import renderer as renderer_checks
from pilot_read import read as pilot_checks, REPLY, QUERY

def read(record):
    controls = inputs(record, 'Q06.1', 'M06.6', 'input_loop', ["evidence/E65.json","evidence/E65b.json"],
                      '0.45.0', 'D8.2.md', dispatcher=False)
    cases = record['cases']
    renderer, pilot = controls
    require(all(all(v.values()) for v in renderer_checks(renderer).values()), 'renderer')
    require(all(t['key_order'] for t in pilot_checks(pilot)), 'keys')
    prompt, = [r for r in renderer['result'] if r['trial'] == 'prompt']
    late, = [r for r in pilot['trials'] if r['late']]
    require(late['successor'] == (REPLY + b'NEXT\n').hex(), 'successor control')
    return {
        'writes': cases['writes'] == [prompt['timeline'][2][2], '1b5b3f75', QUERY.hex()],
        'survivor': cases['split'] == 3 and cases['cancelled']['kind'] == 'cancelled'
                    and same_json(cases['reply'], prompt['results'][2]) and cases['applied'] is True,
        'primary': cases['primary'] == prompt['bytes'],
        'inline': same_json(cases['inline']['reply'], {'kind':'keyboard','flags':0})
                  and cases['inline']['timing'] == {'sentAt':8,'receivedAt':8},
        'late': cases['partial'] == 2 and cases['old']['kind'] == 'retired'
                and cases['next']['reason'] == 'unresolved-reply' and cases['next']['possibleLateReply'] is True,
        'successor': cases['successor'] == late['successor'],
        'cleanup': cases['live'] is True and cases['listeners'] == 1
                   and not any(cases[k] for k in ['active','timers','pending'])
    }

if __name__ == '__main__':
    original = load('E153')
    reviewed = load('E153c')
    prior = load('E153b')
    require(all(read(prior).values()) and same_json(prior['cases'], reviewed['cases']), 'prior')
    require(same_json(original['cases'], reviewed['cases']), 'reviewed schedule')
    report({**read(original), **{'reviewed '+key: value for key, value in read(reviewed).items()}})
