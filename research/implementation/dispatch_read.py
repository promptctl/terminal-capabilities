"""Q31.1. Identify a stale callback directly, then compare the installed assessment."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import HERE, ROOT, digest, require, same_json
from stripe_read import load

FIRST = dict(provider='A', registration=1, label='there', uri='https://example.org/one', frame=1)
SWAP = dict(provider='B', registration=2)
TWO = 'https://example.org/two'
ORIGINAL = 'f1c650553f36a2e4e75c24802d1119c5521c5aef52bc1a630331658c64487b4c'


def controls(raw, method, recorder):
    require((raw['question'], raw['method'], raw['recorder_sha256']) == ('Q31.1', method, recorder) and
            raw['harness_sha256'] == digest(ROOT/'foundations/chrome.mjs') and
            raw['lock_sha256'] == digest(ROOT/'foundations/package-lock.json'), 'instrument')
    require(raw['system'] == 'darwin' and raw['engine'] == '6.0.0' and raw['node'] == 'v26.15.0' and
            raw['playwright'] == '1.66.0' and raw['chrome'] == '159.0.8154.108' and raw['disconnected'] is True
            and raw['pages'] == ['about:blank'] and not raw['errors'], 'browser')


def visible(frame, state, osc, sent):
    label, uri = state['label'], state['uri']
    wire = '\x1b[H['+('\x1b]8;;'+uri+'\x1b\\'+label+'\x1b]8;;\x1b\\' if osc else label)+']'
    require(frame['sent'] == (wire if sent else '') and frame['grid'] == [80, 21] and
            (frame['x'], frame['y'], frame['dx'], frame['dy']) == (8, 8, 9.6, 18) and
            frame['text'] == frame['rendered'] == '['+label+']' and
            frame['uris'] == [None]+[uri if osc else None]*5+[None], 'visible label')


def expected(state, column):
    return [] if column in (1, 7) else [dict(provider=state['provider'], registration=state['registration'],
        uri=state['uri'], row=1, start=2, end=6, lastRow=1, accepted=True)]


def read(native, provider, cases):
    controls(native, 'M31.1', ORIGINAL)
    controls(provider, 'M31.1b', digest(HERE/'dispatch.mjs'))
    answers = iter(cases)
    checks = {}
    for raw, changes in [
            (native, dict(provider=SWAP, uri=dict(frame=2, uri=TWO), label=dict(frame=2, label='other'),
                          repaint=dict(frame=2), plain={})),
            (provider, dict(provider=SWAP, target=dict(registration=2, uri=TWO)))]:
        order = [(key, col) for key in changes for col in ([None] if key == 'plain' else [1,2,3,4,5,6,7,None])]
        for i, (visit, (name, column)) in enumerate(zip(raw['visits'], order, strict=True)):
            key = raw['method']+'/'+str(i)
            state = dict(FIRST, **changes[name])
            osc = raw is native and name != 'plain'
            require(visit['name'] == name and visit['state'] == state and visit['ms'] > 0 and visit['disposed'] is True,
                    'intervention')
            visible(visit['display'], state, osc, not column or state['frame'] == 2)
            answer = next(answers)
            require(answer['handle'] == key and answer['elapsed'] > 0, 'widget')
            if column:
                visible(visit['before'], FIRST, osc, True)
                prime, click = visit['prime'], visit['stationary']
                require(prime['column'] == click['column'] == column and
                        same_json(prime['callbacks'], expected(FIRST, column)), 'prime')
                # [LAW:verifiable-goals] One retained counterexample. Changing its destination challenges the finding.
                wrong = name == 'target' and column == 6
                checks[key+'/stationary'] = same_json(click['callbacks'], expected(FIRST if wrong else state, column))
                checks[key+'/first'] = (answer['early'] == dict(
                    activation=dict(status='unsafe', reason='dispatch.mismatch'), action='fallback', text='plain-url')
                    if wrong else answer['early'] == dict(
                    activation=dict(status='unknown', reason='dispatch.incomplete'), action='use', text='include-url'))
                checks[key+'/old'] = answer['prior'] == dict(
                    activation=dict(status='unknown', reason='span.changed'), action='use', text='include-url')
            else:
                require(all(visit[k] is None for k in ('before','prime','stationary')) and
                        answer['early'] is None and answer['prior'] is None, 'fresh')
            require([g['column'] for g in visit['moved']] == list(range(1,8)), 'coverage')
            hits = [g['callbacks'] for g in visit['moved']]
            if name == 'plain':
                require(hits == [[]]*7, 'negative')
                checks[key+'/plain'] = answer['sweep']['activation']['status'] == 'unknown'
            else:
                clean = same_json(hits, [expected(state, c) for c in range(1,8)])
                if not column:
                    require(clean, 'positive')
                checks[key+'/moved'] = clean
                checks[key+'/decision'] = answer['sweep'] == dict(action='use', text='linked-label' if osc else 'include-url',
                    activation=dict(status='exact', reason='dispatch.confirmed', encoding='osc8' if osc else 'plain'))
    require(next(answers, None) is None, 'extra widget')
    return checks


def replay(trial, original=None):
    # [LAW:verifiable-goals] Bind each instrument revision to its own installed archive and source captures.
    require((trial['question'], trial['method'], trial['package']) == ('Q31.1', 'M31.1b', '0.30.0') and
            trial['node'] == 'v26.15.0' and trial['elapsed_ns'] > 0 and same_json(trial['exit'], 0)
            and not trial['diagnostics'], 'installed comparison')
    require(trial['caller'] == (original or digest(HERE/'dispatches.mjs')) and
            trial['recorder'] == digest(HERE/'dispatches.py') and
            trial['controls'] == {p: digest(ROOT/p) for p in ('evidence/E106.json','evidence/E106b.json')}, 'provenance')
    heading = 'First checks' if original else 'Package checks'
    section, = [s for s in (HERE/'D5.4.md').read_text().split('\n## ') if s.startswith(heading+'\n')]
    require(len(trial['sha256']) == 64 and any(line.startswith('Node '+trial['node']+' passed ') and
            'The 0.30.0 archive SHA-256 was '+chr(96)+trial['sha256']+chr(96) in line
            for line in section.splitlines()), 'archive')
    return read(load('E106'), load('E106b'), trial['cases'])


if __name__ == '__main__':
    first = replay(load('E107'), '78d70fb7ea875ef79c1409277dd9fdf609ce3b708dc235e2c93e3096cf863ad1')
    results = {'first/'+key: v for key,v in first.items()}
    results.update(replay(load('E107b')))
    failed = [key for key, value in results.items() if not value]
    print(len(results), 'checks. Challenged', failed)
    sys.exit(bool(failed))
