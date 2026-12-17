"""M04.4 offline comparison. No Node, terminfo database or detector required."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import receipt, require, same_json, swatches

PILOT = ('7551089e1099078385dd67db3f9b7b1d74cee4f7ba5269dbe9503678827cb3d5',
         '0d8ab4fe02ef8de266fcf51788d526b5664ceb865fd26eb42467601c4c3f0586')
TERM = 'pctlcolour'


def treatments(pilot):
    entry = dict(term=TERM, status='found', origin='private')

    def local(level, **values):
        return dict(bits=[], terminfo=dict(entry, values=values)), level

    def report(level, *bits, **fields):
        return dict(bits=list(bits), **fields), level

    direct, rgb = local('rgb', colors=256, Tc=True)
    yield 'database', (direct, rgb), local('indexed', colors=256)
    yield 'unmatched', report('unknown', terminfo=dict(direct['terminfo'], term='old')), report(
        'unknown', terminfo=dict(term=TERM, status='missing', origin='fixture'))
    yield 'counts', local('rgb', colors=2**24), local('basic', colors=8)
    yield 'corrected', report('indexed', terminfo=dict(direct['terminfo'], corrections={'Tc': False})), local('rgb', RGB=True)
    yield 'channels', local('rgb', RGB='8/8/8'), local('unknown', RGB='5/6/5')
    yield 'templates', local('rgb', setrgbf='fg', setrgbb='bg'), local('unknown', setrgbf='fg')
    high, low = report('rgb', 24), report('basic', 4)
    yield 'reports', high, low
    yield 'reverse', low, high
    stale = report('unknown', -24) if pilot else report('unknown', 24, stale=True)
    yield 'stale', stale, report('none', 1)
    yield 'conflict', report('indexed', 24, 8), report('basic', 4, terminfo=direct['terminfo'])
    if not pilot:
        yield 'recipient', report('unknown', 24, detached=True), high
        yield 'malformed', local('unknown', RGB='8/8/8x'), local('rgb', RGB=8)
    for name in ['CI=1', 'CI=0', 'NO_COLOR=0', 'FORCE_COLOR=0', 'FORCE_COLOR=', 'FORCE_COLOR=3']:
        yield name, high, low


def read(data, comparison='release'):
    pilot = comparison == 'pilot'
    heading = {'pilot': 'First comparison', 'expanded': 'Expanded comparison',
               'interim': 'Policy comparison', 'blocked': 'Blocked encoding comparison',
               'release': 'Package checks'}[comparison]
    receipt(data, ('Q04.1', 'M04.4'), 'D3.1.md', 'depth', '0.22.0',
            heading,
            PILOT if pilot else None)
    require(data['baseline'] == '1a58b87fd8eb45a643647242403869d6895a10bad0b99969af927d8559b8d9f7', 'baseline')
    require(data['source'] == 'pctlcolour|controlled colour comparison,\n\tcolors#256,\n\tTc,\n' and
            data['description'] == ['pctlcolour|controlled colour comparison,', 'Tc,', 'colors#256,'] and
            all(data['tools'][key].startswith('ncurses ') for key in ['tic', 'infocmp']), 'database')
    require(all(run['ns'] > 0 for run in data['cost'].values()), 'duration')
    results = {'first answers': [data['cost'][k]['encoding'] for k in ['previous', 'current']] == ['indexed', 'rgb']}
    streams = [bytes.fromhex(raw).split(b'\n') for raw in data['streams']]
    require(len(streams) == 2 and all(stream.pop() == b'' for stream in streams), 'stream count or boundary')
    for trial, row, (name, left, right), out, err in zip(data['trials'], data['rows'], treatments(pilot), *streams, strict=True):
        env = dict(TERM=TERM)
        if '=' in name:
            key, value = name.split('=')
            env[key] = value
        require(same_json(trial, dict(name=name, env=env, writers=[left[0], right[0]])), 'treatment '+name)
        request = {'NO_COLOR=0': 'never', 'FORCE_COLOR=0': 'never', 'FORCE_COLOR=': 'minimum',
                   'FORCE_COLOR=3': 'rgb'}.get(name, 'auto')
        for target, result, (writer, level), raw in zip(('stdout', 'stderr'), row, (left, right), (out, err), strict=True):
            require(result['tty'] is True and result['target'] == target, 'writer')
            expected = {'unknown': 'colour.unknown', 'none': 'colour.unavailable'}.get(level)
            if request == 'never':
                expected = 'colour.disabled'
            if name == 'CI=1':
                expected = 'sink.ci'
            action = (dict(kind='fallback', text='plain', cause=expected) if expected else
                      dict(kind='use', encoding=level, forced=request != 'auto'))
            depth = result['depth']
            raw_bits = writer['bits']
            inactive = writer.get('stale') or writer.get('detached') or any(b < 0 for b in raw_bits)
            indices = [] if inactive else list(range(len(raw_bits)))
            observed = swatches(raw)
            hint = 'rgb' if name == 'conflict' and target == 'stderr' else 'unknown' if indices else level
            source = 'host' if indices else 'unavailable' if level == 'unknown' else {
                'database': 'Tc', 'counts': 'direct', 'templates': 'setrgb'
            }.get(name, 'RGB') if level == 'rgb' else 'colors'
            if source not in ('host', 'unavailable'):
                source = 'terminfo.'+source
            require({'action', 'inferred', 'requested', 'reason', 'effective'} <= result.keys() and
                    {'level', 'source', 'hint', 'readings', 'effective', 'disagreement'} <= depth.keys() and
                    {'level', 'source'} <= depth['hint'].keys() and ('reported' in depth) == bool(indices),
                    'partial report')
            origin = 'terminfo.Tc' if indices and hint == 'rgb' else 'unavailable' if indices else source
            fields = {'kind', 'text', 'cause'} if result['action']['kind'] == 'fallback' else {'kind', 'encoding', 'forced'}
            require(fields <= result['action'].keys(), 'partial action')
            results[name+' '+target] = (result['inferred'] == depth['level'] == level and
                result['requested'] == request and same_json(result['action'], action) and
                result['reason'] == (expected or ('colour.auto' if request == 'auto' else 'colour.forced')) and
                same_json(depth['readings'], indices) and same_json(depth['effective'], [len(raw_bits)]) and
                depth['disagreement'] is (name == 'conflict') and
                same_json(result['effective'], {'FORCE_COLOR=': 4, 'FORCE_COLOR=3': 24}.get(name, 1)) and
                depth['source'] == source and same_json(depth['hint'], dict(level=hint, source=origin)) and
                depth.get('reported') == (level if indices else None) and
                observed == (level if expected is None else 'plain'))
    return results


if __name__ == '__main__':
    path = Path(sys.argv[1])
    results = read(json.loads(path.read_bytes()), sys.argv[2].removeprefix('--') if len(sys.argv) > 2 else 'release')
    failed = [key for key, passed in results.items() if not passed]
    if failed:
        raise SystemExit('Contrary: '+', '.join(failed))
    print(len(results)-1, 'writer decisions agree with the raw streams. First answers verified.')
