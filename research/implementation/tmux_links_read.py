"""M02.3. Compare the installed caller to live and saved recipient observations."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import ROOT, installed, link_cells, require, same_json
from tmux_grid_read import read as grid
from foundations.builds import read as envelopes, read_native


def recipients(live, wrapped, native):
    for row, observation in zip(live['rows'], grid(live), strict=True):
        control = row['before']
        term, _, _, csv = control['client'].split('|')
        client = dict(version=live['version'], binary=live['binary'], term=term, visible=True,
                      features=csv, request=row['request'] or 'default', allowPassthrough=control['option'])
        valid = (observation['exact_bytes'] and
                 observation['native'] == ('linked' if row['request'] else 'plain') and
                 observation['wrapped'] == ('linked' if row['setting'] == 'on' else 'absent'))
        yield client, observation['native'] == 'linked', observation['wrapped'] == 'linked', valid
    errors = envelopes.validate(wrapped, envelopes.COLLECTOR.read_bytes())
    require(not errors, str(errors))
    for row in wrapped['cases']:
        client = dict(version=row['version'], binary=row['binary_sha256'], term=row['description'],
                      visible=True, allowPassthrough=row['setting'])
        raw = bytes.fromhex(row['output_hex'])
        require(b' SAFE_CONTROL' in raw, 'missing wrapped plain control')
        yield client, None, envelopes.LINK in raw, True
    errors, accepted, excluded = read_native.validate(native)
    require(not errors, str(errors))
    for row in native['cases']:
        term, _, _, csv = row['client_report'].split('|')
        client = dict(version=row['version'], binary=row['binary_sha256'], term=term,
                      visible=True, request=row['feature_requested'], features=csv.split(','))
        key = row['version'].removeprefix('tmux '), row['feature_requested']
        raw = bytes.fromhex(row['output_hex'])
        require(raw.endswith(b' SAFE_CONTROL\r\n'), 'native control')
        result = None if key in excluded else next(ok for v, req, ok in accepted if (v, req) == key)
        yield client, result, None, True


def candidate(item, observed, source):
    expected = {None: 'unknown', True: 'supported', False: 'unsupported'}[observed]
    return (item['support'] == expected and
            [r['citation']['evidence'] for r in item['rules']] == ([] if observed is None else [source]))


def read(record):
    files = ['evidence/E86b.json', 'foundations/builds/E28.json', 'foundations/builds/E28c.json',
             'foundations/builds/E28b.json']
    live, wrapped, native, terminal = installed(record, 'Q02.1', 'M02.3', 'tmux_links', files,
                                                '0.20.0', 'D2.2.md')
    require(set(link_cells(terminal)['0.11.0 (8dbaa0b)']) == set(range(2, 7)), 'launcher control')
    for row, (client, direct, envelope, valid) in zip(record['rows'], recipients(live, wrapped, native), strict=True):
        require(same_json(row['request'], dict(client=client, identity='alacritty 0.11.0 (8dbaa0b)')), 'treatment')
        result = row['result']
        require(result['status'] == 'closed' and result['passive']['support'] == 'unknown' and
                result['passive']['action']['text'] == 'plain-url', 'session')
        plan = result['transport']
        source = 'E86b' if client['version'] == 'tmux 3.8a' else 'E28c'
        correct = candidate(plan['native'], direct, source) and candidate(plan['wrapped'], envelope, 'E28')
        route = ('native' if direct else 'wrapped' if envelope else
                 'unavailable' if direct is False and envelope is False else 'unknown')
        delivery, advice = result['delivery'], result['advice']
        expected = {'unavailable': 'blocked', 'unknown': 'unknown'}.get(route, 'delivered')
        action = (dict(kind='use', encoding='osc8', text='include-url',
                       route=[dict(kind=route, at=0), dict(kind='native', at=1)]) if expected == 'delivered'
                  else dict(kind='fallback', text='plain-url', cause='path.'+expected))
        parser = result['parser']
        step = delivery['steps'][0]
        kind = route if expected == 'delivered' else expected
        yield (client['version'], route, valid and correct and plan['route'] == route and
               parser['disposition'] == 'applied' and parser['at'] == 1 and parser['inferred'] == 'supported' and
               (parser['source'], parser['product'], parser['version']) == ('declared', 'alacritty', '0.11.0') and
               step['at'] == 0 and step['kind'] == kind and step['source'] == 'tmux' and
               delivery['outcome'] == expected and same_json(delivery['steps'][0]['tmux'], plan) and
               advice['support'] == 'supported' and same_json(advice['action'], action))


if __name__ == '__main__':
    for version, route, agrees in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(version, route, 'agrees' if agrees else 'contrary')
