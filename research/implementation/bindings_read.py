"""Offline M17.5 checks for Keyboard bindings from delivered events."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import inputs, load, require, report, same_json
import key_events_read as observed

SKIP = ['skip','unmeasured',[]]


def bound(encoding):
    return ['bind','delivered',[encoding]]


def read(record):
    controls = inputs(record, 'Q17.1', 'M17.5', 'bindings', ["evidence/E61d.json","evidence/E61g.json"],
                      '0.44.0', 'D8.1.md', dispatcher=True)
    cases = record['cases']
    original, dropped = controls
    checks = {}
    for path, run in original['runs'].items():
        observed._run(run, path)
        for name, mode in run['child']['modes'].items():
            here = path + '/' + name
            trial = cases[here]
            def callback(event, key, phase, modifier=None):
                return any(c['input'] == key and c['key'].get('eventType','press') == phase
                           and (not modifier or c['key'][modifier]) for c in mode['events'][event]['callbacks'])
            require(callback('plain_x','x','press') and trial['control'] == bound('legacy'), 'plain control')
            raw = mode['events']['ctrl_c']['forwarded_hex']
            press = bound('legacy' if raw == '03' else 'csi-u')
            if not callback('ctrl_c','c','press','ctrl'):
                require(bytes.fromhex(raw) == b'\x1b[27;5;99~', 'pane encoding')
                press = ['skip','wire-only',['modifyOtherKeys']]
            checks[here+'/press'] = trial['press'] == press
            for k, yes, encoding in [
                    ('release',callback('ctrl_c','c','release','ctrl'),'kitty-events'),
                    ('repeat',callback('repeat_a','a','repeat'),'kitty-events'),
                    ('shift',callback('shifted_punctuation','1','press','shift'),'csi-u')]:
                checks[here+'/'+k] = trial[k] == (bound(encoding) if yes else SKIP)
    observed._legacy_proxy(dropped,'tmux')
    for route,encoding in [('direct','kitty-events'),('pane','legacy')]:
        checks[route+'/filter'] = cases[route+'/before'] == bound(encoding) and cases[route+'/after'] == SKIP
    checks['zero'] = cases['zero']['kind'] == 'flags' and same_json(cases['zero']['flags'],0)
    checks['timeout'] = cases['timeout']['reason'] == 'timeout'
    checks['refusal'] = cases['refusal']['result']['reason'] == 'host-declined' and cases['refusal']['result']['possibleLateReply'] is False
    failed = load('E152')['cases']['refusal']['result']
    checks['after commitment'] = failed['reason'] == 'write.skipped' and failed['possibleLateReply'] is True
    checks['alias'] = cases['alias'][0] == 'ambiguous'
    return checks

if __name__ == '__main__':
    report(read(load('E152b')))
