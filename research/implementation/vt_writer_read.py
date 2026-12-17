"""M13.9. Derive the stream and mask observations without loading a detector."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import ROOT, digest, receipt, require, same_json
from foundations.windows.read import validate
from windows_read import read as windows

# [LAW:verifiable-goals] The reference masks are the E48b transition and E24 controls followed by synthetic contrasts.
CASES = [('before', 439, 3, 3), ('active', 945, 7, 7), ('after', 439, 3, 3),
         ('error', 503, ('pipe', 'failed'), ('conpty', 'failed')), ('device', 503, ('conpty', 7), None),
         ('split', 512, 7, 3), ('swap', 512, 3, 7), ('echo', 4, 4, 5), ('direction', 512, 513, 1),
         ('missing', 4, 'invalid', 'unavailable'), ('redirect', 0, ('pipe', 7), ('file', 7))]


def facts(case):
    transport, mask = case if isinstance(case, tuple) else (None, case)
    result = dict(transport=transport) if transport else {}
    if mask is not None:
        result['mode'] = dict(status='read', flags=mask) if isinstance(mask, int) else dict(status=mask)
        if mask == 'failed':
            result['mode']['error'] = 6
    return result


def predict(output, arm):
    mode = output.get('mode') if arm != 'withheld' else None
    flags = mode.get('flags') if mode else None
    transport = output.get('transport')
    plain = transport in ('pipe', 'file')
    if arm == 'previous':
        return None, None if flags is not None and not plain else 'sink.redirected'
    rule = 'redirected' if plain else 'unmeasured' if flags is None else {
        1: 'disabled', 3: 'disabled', 4: 'unprocessed', 5: 'console', 7: 'console', 513: 'disabled'}[flags]
    status = {'console': 'enabled', 'unmeasured': 'unknown'}.get(rule, 'disabled')
    vt = dict(platform='windows', status=status, rule='vt.'+rule,
              action='controls' if rule == 'console' else 'literal')
    if transport:
        vt['transport'] = transport
    if mode:
        vt['mode'] = mode
    if flags is not None:
        vt.update(vt=flags in (4, 5, 7), processedOutput=flags != 4)
    return vt, None if rule == 'console' else vt['rule']


def read(data, heading='Package checks'):
    receipt(data, ('Q13.1', 'M13.9'), 'D4.1.md', 'vt_writer', '0.24.0', heading)
    require(data['previous'] == 'a67a3607df49fe5f992c2f52bbb4f50ed4f1eca8caedfda893fa3839c403a094', 'baseline')
    require(data['env'] == dict(TERM='xterm-256color', COLORTERM='truecolor') and
            same_json(data['pipes'], [True, True]), 'setup')
    # [LAW:verifiable-goals] Retain the original negative controls, including native restoration.
    require(digest(ROOT/'foundations/windows/E24.json') ==
            'f2adc6979a849dd91805a703ff117773eb81394beae5f8c5c8047dfe12d67847' and
            digest(ROOT/'evidence/E48b.json') ==
            'ae517616ba5528c92ad5c1753a0a9d39af3053fa261e35a02c4391a76c799c47', 'reference controls')
    reference = json.loads((ROOT/'foundations/windows/E24.json').read_bytes())
    validate(reference, ROOT/'foundations/windows')
    require(reference['cleanup']['collector_owned_children_closed'] is True, 'console cleanup')
    comparison = json.loads((ROOT/'evidence/E48b.json').read_bytes())
    require('incomplete' not in windows(comparison)['conemu-native'], 'foreground comparison')
    streams = [bytes.fromhex(raw).split(b'\n') for raw in data['streams']]
    require(len(streams) == 2 and all(len(s) == len(CASES)*3+1 and s.pop() == b'' for s in streams), 'boundaries')
    require(len(data['rows']) == len(CASES)*6, 'row count')
    outcomes = {}
    for case, trial in zip(CASES, data['trials'], strict=True):
        name, stdin, left, right = case
        expected = [facts(left), facts(right)]
        require(same_json(trial, dict(name=name, input=stdin, outputs=expected)), 'treatment')
        for arm in ['previous', 'withheld', 'current']:
            for index, handle in enumerate(['stdout', 'stderr']):
                row = data['rows'][len(outcomes)]
                label = '/'.join([name, arm, handle])
                prefix, payload = streams[index].pop(0).split(b'|')
                require(prefix == label.encode() and row['label'] == label and type(row['ns']) is int and
                        row['ns'] > 0, 'writer identity or clock')
                require(re.fullmatch(rb'(X|\x1b\[[0-9;]+mX\x1b\[0m)\.', payload), 'frame or reset')
                vt, cause = predict(expected[index], arm)
                # [LAW:parse-dont-validate] Missing evidence invalidates even an already contrary answer.
                fields = {'kind', 'encoding', 'forced'} if row['action']['kind'] == 'use' else {'kind', 'cause', 'text'}
                require(fields <= row['action'].keys(), 'partial action')
                mode = row.get('vt', {}).get('mode')
                if mode is not None:
                    require('status' in mode and (mode['status'] != 'read' or 'flags' in mode) and
                            (mode['status'] != 'failed' or 'error' in mode), 'partial mode')
                require(('vt' in row) == (vt is not None) and (not vt or vt.keys() <= row['vt'].keys()) and
                        'kind' in row['action'] and 'input' in row, 'partial report')
                action = dict(kind='fallback', text='plain', cause=cause) if cause else dict(
                    kind='use', encoding='rgb', forced=False)
                outcomes[label] = (row['input'] is (stdin in (512, 945)) and same_json(row.get('vt'), vt) and
                                   same_json(row['action'], action) and
                                   payload == (b'X.' if cause else b'\x1b[38;2;94;135;175mX\x1b[0m.'))
    return outcomes


if __name__ == '__main__':
    failed = [k for k, v in read(json.loads(Path(sys.argv[1]).read_bytes()), *sys.argv[2:]).items() if not v]
    if failed:
        raise SystemExit('Contrary: '+', '.join(failed))
    print('Verified 66 labelled decisions and their received bytes.')
