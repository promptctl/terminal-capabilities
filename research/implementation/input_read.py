"""Replay the foreground dispatcher and its successor without a terminal."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from diagnostics_read import require, same_json


def read(record):
    require((record['question'], record['method']) == ('Q28.1', 'M28.3'), 'registration')
    require(record['node'].startswith('v26.') and re.fullmatch(r'0\.\d+\.\d+', record['package']) and
            re.fullmatch('[0-9a-f]{64}', record['sha256']) and record['python'] and record['system'] and
            record['utc'], 'provenance')
    for key, path in [('caller', 'input.mjs'), ('recorder', 'input.py'), ('helper', 'handoff.py'), ('barrier', 'paste.py')]:
        require(record[key] == sha256((HERE/path).read_bytes()).hexdigest(), path)
    cases = {'line': 'line', 'acquired': 'acquire', 'inherited': 'inherited', 'denied': None,
             'absent': None, 'failure': 'acquire', 'polling': None, 'threshold': None}
    require([row['case'] for row in record['trials']] == list(cases), 'treatments')
    cooked = dict(canonical=True, echo=True, signals=True, vmin=1, vtime=0)
    raw = dict(canonical=False, echo=False, signals=False, vmin=1, vtime=0)
    results = {}
    for row in record['trials']:
        name = row['case']
        mode, seen = cases[name], row['decision']
        entry = {'inherited': raw, 'polling': dict(raw, vmin=0), 'threshold': dict(raw, vmin=2)}.get(name, cooked)
        common = dict(direction='input', platform='posix')
        inputs = [dict(common, handle='stdin', transport='pipe', foreground=False, isTTY=False, reader='other')]
        if name != 'absent':
            inputs.append(dict(common, handle='tty', isTTY=True, foreground=True, termios=entry,
                               reader='denied' if name == 'denied' else 'caller',
                               change='allow' if mode == 'acquire' else 'deny'))
        require(same_json(seen['inputs'], inputs) and same_json(row['entry'], entry), 'input control')
        require(row['restored'] is True and same_json(row['exit'], 0), 'cleanup')
        require(row['observed']['data'] == 'dataset\n', 'pipe')
        # [LAW:verifiable-goals] Derive expected actions from the treatment, independently of library advice.
        choice = dict(kind='use', mode=mode, index=1) if mode else None
        keys = mode in ('acquire', 'inherited')
        line = dict(kind='use', mode='line', index=1) if name in ('line', 'acquired', 'failure') else None
        decline = dict(kind='decline', cause='input.no-handle')
        standalone = same_json(seen['choices']['line'], line or decline) and same_json(
            seen['choices']['raw'], choice if keys else decline)
        prompt = same_json(seen['prompt'].get('binding'), line) and seen['prompt']['kind'] == ('use' if line else 'decline')
        picker = seen['picker'] == ('available' if keys else 'line' if line else 'blocked')
        action = seen['action']
        picker &= same_json(action.get('binding'), choice) and action['kind'] == ('use' if keys else 'fallback')
        callback = 'key:k' if keys else 'line:yes\n' if line else 'none'
        if name == 'failure':
            callback += ':failed'
        results[name] = dict(binding=standalone and prompt and picker,
                             dispatch=row['stimulus'] == (b'k' if keys else b'yes\n' if line else b'').hex()
                             and row['observed']['callback'] == callback and row['queued'] is keys,
                             mode=row['changed'] is (mode == 'acquire') and same_json(row['active'], raw if keys else entry),
                             preserved=row['preserved'] is True and same_json(row['handoff'], entry),
                             successor=row['successor'] == b'NEXT\n'.hex())
    return results


if __name__ == '__main__':
    results = read(json.loads(Path(sys.argv[1]).read_bytes()))
    for name, checks in results.items():
        print(name, checks)
    sys.exit(0 if all(all(row.values()) for row in results.values()) else 1)
