"""Read M28.2 without Node, the collector or the library."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent


def require(condition, field):
    if not condition:
        raise ValueError(field)


# [LAW:parse-dont-validate] A JSON boolean cannot address the caller's array by integer index.
def same_json(left, right):
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def read(record):
    require((record['question'], record['method']) == ('Q28.1', 'M28.2'), 'registration')
    require(record['node'].startswith('v26.') and re.fullmatch(r'0\.\d+\.\d+', record['package']) and
            re.fullmatch('[0-9a-f]{64}', record['sha256']) and record['python'] and record['system'] and
            record['pager'].startswith('less ') and record['utc'], 'provenance')
    for key, path in [('recorder', 'diagnostics.py'), ('caller', 'diagnostics.mjs'), ('helper', '../npm_field.py')]:
        require(record[key] == sha256((HERE/path).read_bytes()).hexdigest(), path)
    # [LAW:verifiable-goals] Expected routes are fixed before inspecting the observed selection.
    controls = {'terminal': ('pty', 'diagnostic', 1), 'pager': ('pipe', 'diagnostic', 1),
                'alias': (None, 'report', 2), 'hidden split': ('pipe', None, 2),
                'hidden shared': (None, None, 2), 'decline': (None, None, None)}
    require([row['name'] for row in record['trials']] == list(controls), 'treatments')
    results = {}
    for row in record['trials']:
        name, sinks = row['name'], row['sinks']
        kind, identity, expected = controls[name]
        wanted = {'report': 'pipe'}
        if kind:
            wanted['diagnostic'] = kind
        if expected is not None:
            wanted['alternate'] = 'pty'
        require({k: s['kind'] for k, s in sinks.items()} == wanted, 'topology')
        err = dict(role='pager' if name == 'pager' else 'human', output=dict(isTTY=kind == 'pty'))
        if identity:
            err['sink'] = identity
        inputs = [dict(role='machine', sink='report', output=dict(isTTY=False)), err]
        if 'alternate' in wanted:
            inputs.append(dict(role='human', sink='alternate', output=dict(isTTY=True)))
        require(same_json(row['writers'], inputs) and row['cleaned'] is True and same_json(row['exit'], 0), 'caller')
        for sink in sinks.values():
            previous = 0
            for elapsed, count in sink['reads']:
                require(previous <= elapsed <= sink['end_ns'] and count > 0, 'read order')
                previous = elapsed
            require(0 <= sink['end_ns'] <= 10_000_000_000, 'deadline')
            require(sink['eof'] is True and sink['replacements'] == 0 and
                    sum(size for _, size in sink['reads']) == sink['bytes'] == len(sink['utf8'].encode()), 'capture')
        raw = sinks['report']['utf8']
        # [LAW:verifiable-goals] Malformed output after complete capture refutes delivery.
        try:
            intact = json.loads(raw) == {'missing': ['example']} and raw == '{"missing":["example"]}\n'
        except json.JSONDecodeError:
            intact = False
        received = {'diagnostic': 1, 'alternate': 2}
        complete = all(s['utf8'] == (('missing dependency\r\n' if s['kind'] == 'pty' else 'missing dependency\n')
                       if expected == received[k] else '') for k, s in sinks.items() if k in received)
        if name == 'pager':
            complete = complete and row['received'] == 'missing dependency\n'
        action = dict(kind='decline') if expected is None else dict(kind='write', index=expected)
        results[name] = dict(report=intact, human=complete, decision=same_json(row['action'], action))
    return results


if __name__ == '__main__':
    results = read(json.loads(Path(sys.argv[1]).read_bytes()))
    for name, checks in results.items():
        print(name, checks)
    sys.exit(0 if all(all(row.values()) for row in results.values()) else 1)
