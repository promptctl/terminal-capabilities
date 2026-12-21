"""Independent, offline interpretation of the installed startup and successor comparisons."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import HERE, ROOT, digest, load, report, require, same_json


def expected(fg=None, bg=None, *, reasons, theme='dark', source='COLORFGBG', indices=(7, 0), late=False):
    return dict(foreground=fg, background=bg, theme=theme, source=source, possibleLateReply=late,
                indices=dict(foreground=indices[0], background=indices[1]),
                reasons=dict(foreground=reasons[0], background=reasons[1]))


def check_host(record, checks):
    host = record['host']
    run = host['runs']['direct']
    child = run['child']
    require('failure' not in host and 'failure' not in child and
            host['method'] == record['method'] and host['question'] == record['question'] and
            host['recorder_sha256'] == record['recorder'] and
            host['harness_sha256'] == digest(ROOT/'foundations/surface.py') and
            host['build'].startswith('kitty 0.51.1 ') and 'background=#112233' in host['profile'] and
            'foreground=#e8d8c8' in host['profile'] and run['removed'] and not run['host_exit'] and
            child['foreground'] and child['restored'] and child['term'] == 'xterm-kitty', 'private host')
    for key, request, response in [
            ('warmup', b'\x1b[3;7H\x1b[6n', b'\x1b[3;7R'),
            ('10', b'\x1b]10;?\x1b\\', b'\x1b]10;rgb:e8e8/d8d8/c8c8\x1b\\'),
            ('11', b'\x1b]11;?\x1b\\', b'\x1b]11;rgb:1111/2222/3333\x1b\\')]:
        step = child[key]
        require(step['sent'] == request.hex() and step['reply'] == response.hex() and step['end_ns'] > 0,
                'reference '+key)
    if record['method'] == 'M01.6':
        require(child['alive'] is True, 'kitty barrier')
    result = child['result']
    checks['kitty/answer'] = same_json(result['result'], expected(
        '#e8d8c8', '#112233', reasons=('reply','reply'), source='OSC 11', indices=(None, None)))
    checks['kitty/release'] = (child['returned'] and child['exit'] == 0 and result['raw'] is False and
                               result['flowing'] is None and result['listeners'] == 0)


# [LAW:verifiable-goals] The registered run decides which host must be present.
RUNS = {'E120': ('M01.5', 'v26.15.0'), 'E121': ('M01.5', 'v20.20.2'),
        'E122': ('M01.6', 'v26.15.0'), 'E123': ('M01.6', 'v20.20.2'),
        'E124': ('M01.6', 'v26.15.0'), 'E125': ('M01.6', 'v20.20.2'),
        'E126': ('M01.6', 'v26.15.0'), 'E127': ('M01.6', 'v20.20.2')}


def read(name, record):
    method, node = RUNS[name]
    require(record['question'] == 'Q01.4' and record['method'] == method and 'failure' not in record and
            record['system'].startswith('macOS-27.3-arm64') and record['python'] == '3.15.3' and
            record['node'] == node and record['package'] == '0.35.0', 'registration')
    receipt = f"| {node} | `{record['sha256']}` | {name} |"
    require(len(record['sha256']) == 64 and receipt in (HERE/'simple.md').read_text().splitlines(),
            'package receipt')
    # The two archived instruments at 2b00e78 predate the universal handoff barrier.
    scripts = (('e7939d5fc453d9f1b59d01d1e9909dd2cbb101bfba2e2aa61e30f5e51c46e473',
                '560e8b3bb79d5c35b06be3d24fb57acee83f4596eb6aec8c30c2ef1ad356e6cc')
               if method == 'M01.5' else (digest(HERE/'simple.py'), digest(HERE/'simple.mjs')))
    require((record['recorder'], record['caller']) == scripts and record['paint'] == digest(HERE/'paint.py')
            and record['handoff'] == digest(HERE/'handoff.py'), 'instruments')
    fg, bg = b'\x1b]10;rgb:11/22/33\x07', b'\x1b]11;rgb:ffff/ffff/ffff\x1b\\'
    pair = b'\x1b]10;?\x07\x1b]11;?\x07'
    line = b'NEXT\n'
    pipe = expected(reasons=('not-tty','not-tty'))
    # [LAW:verifiable-goals] Fix the wire stimuli and predicted decisions independently of the child's report.
    predictions = {
        'keys': (pair, b'A'+bg+b'B'+fg+b'C', expected('#112233', '#ffffff', reasons=('reply','reply'),
                                                       theme='light', source='OSC 11')),
        'partial': (pair, fg, expected('#112233', reasons=('reply','timeout'), theme='light', indices=(0,15), late=True)),
        'silent': (pair, b'', expected(reasons=('timeout','timeout'), late=True)),
        'boolean': (b'\x1b]11;?\x07', bg, False),
        'busy': (b'', b'', expected(reasons=('busy','busy'))),
        'pipe-in': (b'', b'', pipe),
        'pipe-out': (b'', b'', pipe)
    }
    checks = {}
    require(record['cases'].keys() == predictions.keys(), 'case coverage')
    for mode, (query, injected, answer) in predictions.items():
        row = record['cases'][mode]
        handoff = row['handoff']
        require(row['canonical'] and row['echo'] and row['closed'] and not row['diagnostics'] and
                handoff['tty'] == [mode != 'pipe-in', mode != 'pipe-out'] and
                row['hint'] == ('0;15' if mode == 'partial' else '7;0') and
                row['inject'] == injected.hex() and 0 <= row.get('query_ns', 0) < row['handoff_ns'], mode+' fixture')
        if method == 'M01.6':
            require(row['alive'] is True, mode+' barrier')
        checks[mode+'/wire'] = (row['query'] == query.hex() and not row['extra'] and
                                (not query or (row['raw'] and row['query_ns'] > 0)) and
                                (mode != 'pipe-out' or row['pipe'] == ''))
        checks[mode+'/result'] = same_json(handoff['result'], answer)
        busy = mode == 'busy'
        checks[mode+'/release'] = (row['restored'] and row['exit'] == 0 and not row.get('killed') and
                                    handoff['listeners'] == int(busy) and handoff['flowing'] is (True if busy else None)
                                    and not handoff.get('raw'))
    cases = record['cases']
    checks['silent/retry'] = same_json(cases['silent']['handoff']['retry'],
                                      expected(reasons=('unresolved-reply','unresolved-reply'), late=True))
    for mode, prefix in [('keys',b'ABC'), ('silent',bg), ('pipe-in',b'')]:
        if mode != 'pipe-in':
            require(cases[mode]['after'] == ((bg if mode == 'silent' else b'')+line).hex(), 'successor control')
        checks[mode+'/next'] = cases[mode]['line'] == (prefix+line).hex()
    if node == 'v26.15.0':
        require('host' in record, 'private host')
        check_host(record, checks)
    return checks


if __name__ == '__main__':
    report({name+'/'+key: ok for name in RUNS
            for key, ok in read(name, load(name)).items()})
