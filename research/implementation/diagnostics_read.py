"""Read M28.2 without Node, the collector or the library."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def require(condition, field):
    if not condition:
        raise ValueError(field)


def read(record):
    require((record['question'], record['method']) == ('Q28.1', 'M28.2'), 'registration')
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
        require(row['writers'] == inputs and row['cleaned'] is True and row['exit'] == 0, 'caller')
        for sink in sinks.values():
            require(sink['eof'] is True and sink['replacements'] == 0 and
                    sum(size for _, size in sink['reads']) == sink['bytes'] == len(sink['utf8'].encode()), 'capture')
        raw = sinks['report']['utf8']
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
        results[name] = dict(report=intact, human=complete, decision=row['action'] == action)
    return results


if __name__ == '__main__':
    results = read(json.loads(Path(sys.argv[1]).read_bytes()))
    for name, checks in results.items():
        print(name, checks)
    sys.exit(0 if all(all(row.values()) for row in results.values()) else 1)
