"""Q31.1 · Check each recipient first, then compare the installed assessment separately."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dispatch_read import controls, load
from link_records import HERE, digest, installed, require, same_json

INSTRUMENT = HERE/'overlap'
FIRST = '225ebcb85556be60f080673091cfbfc16cde05b4e2cb762c39a55f6d4be5b5c0'
URI = 'https://example.org/osc'
COLUMNS = range(1, 8)
LABELS = ['[there] BOTH', '[there] PLUGIN', '[there] TARGET', '[there] EMPTY']


def desktop(raw, method, order, failed=False):
    require((raw['question'], raw['method'], raw['order']) == ('Q31.1', method, order) and
            raw['collector'] == (FIRST if method == 'M31.2' else digest(INSTRUMENT/'desktop.mjs')) and
            raw['extension'] == digest(INSTRUMENT/'extension.cjs') and
            raw['build'] == 'c1c08d4bc39acf595a956a93846b9cd257d466af' and
            raw['chromium'] == '150.0.7871.250' and raw['playwright'] == '1.66.0' and
            raw['node'] == 'v26.15.0' and raw['os'] == '26C60' and raw['arch'] == 'arm64', 'editor build')
    require(raw['removed'] is True and same_json(raw['exit'], [0,None]) and raw['elapsed_ms'] > 0, 'cleanup')
    if failed:
        require(raw['stage'] == 'extension ready' and raw['failure'] == 'Error' and
                'editor' not in raw and raw['widgets'] == raw['actions'] == [], 'startup')
        return
    editor = raw['editor']
    require(raw['stage'] == 'complete' and 'failure' not in raw and 'failure' not in editor and
            editor['version'] == '1.150.0' and editor['ack'] == 117 and editor['armed'] is editor['active'] is True
            and editor['opened'] == editor['closed'] == 2 and editor['grid'] == [112,14], 'editor lifecycle')
    events = [event for step in raw['actions'] for event in step['received']]
    require(same_json(editor['events'], events), 'editor ledger')


def widgets(run, editor):
    if editor:
        grid = (112,14)
        box = dict(x=73, y=550.328125, width=809, height=196)
        pixels = 'a158bd501869492ce0e95136f8920684260f8003ca4cfd92d5b966a5c6e1fb31'
    else:
        grid = (80,21)
        box = dict(x=8, y=8, width=768, height=378)
        pixels = 'a2a22e0ea30199ab0a8922950d193a36355802ecaac6d72672d8cbf7fe89c1a1'
        link = [None]+[URI]*5+[None]
        require(run['stored'] == [[link,[None]*7,link,[None]*7]]*2, 'stored URI')
    for fresh, widget in zip((False, True), run['widgets'], strict=True):
        require(widget['fresh'] is fresh and (widget['cols'], widget['rows']) == grid and
                widget['box'] == box and widget['painted'] == LABELS and widget['after'] == [] and
                sha256(b64decode(widget['png'], validate=True)).hexdigest() == pixels, 'widget')


def schedule(order):
    registration = 0
    for row in (1,2):
        for column in COLUMNS:
            registration += 2
            yield 'prime', row, column, order[0], registration-1
            yield 'stationary', row, column, order[1], registration
    for phase, number in [('moved', registration), ('fresh', registration+1)]:
        for row in (1,2,3,4):
            for column in COLUMNS:
                yield phase, row, column, order[1], number


def recipient(step, order, editor):
    hits = step['received']
    if not hits:
        return 'absent'
    if len(hits) > 1:
        return 'duplicate'
    row = step['row']
    def callback(name, number, uri):
        region = {} if editor else dict(row=row)
        return dict(kind='callback', provider=name, registration=number, uri=uri, start=2, end=6, **region)
    osc = (dict(kind='editor', target='probe') if editor else
           callback('osc', 2 if step['phase'] == 'fresh' else 1, URI))
    if same_json(hits[0], osc):
        return 'osc'
    provider = step['provider']
    if same_json(hits[0], callback(provider, step['registration'], 'action-'+provider)):
        return 'current'
    if step['phase'] == 'stationary' and same_json(
            hits[0], callback(order[0], step['registration']-1, 'action-'+order[0])):
        return 'old'
    return 'unintended'


def compare(run, order, editor):
    widgets(run, editor)
    require(run['order'] == order and len(run['actions']) == 84, 'coverage')
    offers = []
    checks = {}
    for step, spec in zip(run['actions'], schedule(order), strict=True):
        phase, row, col, name, number = spec
        require(same_json([step[k] for k in ('phase','row','column','provider','registration')], spec)
                and step['pending'] == [] and isinstance(step['received'], list)
                and step['ms'] >= (350 if editor else 0), 'attribution')
        if row in (1,2) and phase != 'stationary':
            offers.append(dict(name=name, row=row, registration=number))
        key = f'{phase}/{row}/{col}'
        letter = 2 <= col <= 6
        checks[key+'/pointer'] = step['pointer'] is (letter and (row in (1,3) or row == 2 and not editor))
        # [LAW:verifiable-goals] A changed outcome on the competing row challenges the finding.
        # Missing reference destinations or a failed negative invalidate the comparison.
        observed = recipient(step, order, editor)
        expected = 'absent'
        if letter and row in (1,3):
            expected = 'osc'
        if letter and row == 2:
            expected = 'old' if phase == 'stationary' else 'current'
        if row in (3,4) or row == 2 and phase in ('prime','fresh'):
            require(observed == expected, 'reference destination')
        checks[key+'/target'] = observed == expected
    checks['offers'] = same_json(run.get('editor', run)['offers'], offers)
    return checks


def decisions(surface, order):
    for row in ([2] if surface == 'desktop' else [1,2,3]):
        base = dict(surface=surface, order=order, row=row)
        if row != 3:
            for column in COLUMNS:
                stale = row == 2 and 2 <= column <= 6
                outcome = (dict(status='unsafe', reason='dispatch.mismatch') if stale else
                           dict(status='unknown', reason='dispatch.incomplete'))
                yield dict(**base, phase='stationary', column=column, outcome=outcome)
        for phase in ('moved','fresh'):
            yield dict(**base, phase=phase, column=1, outcome=dict(
                status='exact', reason='dispatch.confirmed', encoding='plain' if row == 2 else 'osc8'))


def read(browser, ab, ba, failed, cases):
    controls(browser, 'M31.2', digest(INSTRUMENT/'browser.mjs'))
    for raw in (browser, ab, ba, failed):
        require(raw['sweepHash'] == digest(INSTRUMENT/'sweep.mjs'), 'gestures')
    desktop(failed, 'M31.2', 'BA', failed=True)
    desktop(ab, 'M31.2', 'AB')
    desktop(ba, 'M31.2b', 'BA')
    checks, expected = {}, []
    for surface, runs in [('browser', browser['comparisons']), ('desktop', [ab,ba])]:
        for order, run in zip(('AB','BA'), runs, strict=True):
            result = compare(run, order, surface == 'desktop')
            checks.update({f'{surface}/{order}/{key}': value for key,value in result.items()})
            expected.extend(decisions(surface, order))
    for index, (actual, prediction) in enumerate(zip(cases, expected, strict=True)):
        checks[f'installed/{index}'] = same_json(actual, prediction)
    return checks


def replay(trial):
    inputs = installed(trial, 'Q31.1', 'M31.2', 'overlap_trial',
                       ['evidence/E108.json','evidence/E109.json','evidence/E109c.json'], '0.30.1', 'D5.5.md')
    return read(*inputs, load('E109b'), trial['cases'])


if __name__ == '__main__':
    checks = replay(load('E110'))
    challenged = [key for key, ok in checks.items() if not ok]
    print(len(checks), 'checks. Challenged', challenged)
    sys.exit(bool(challenged))
