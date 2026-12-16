"""M29.1. Compare installed choices with the registered treatments and the two controls."""
from claim_sources import build, evidence, resolve
from link_records import HERE, digest, require, same_json, link_cells
from tmux_grid_read import read as grid

PARSER = 'alacritty/0.11.0/osc8.parser'
WRAPPER = 'tmux/3.8a/passthrough.delivery/on'
NATIVE = 'tmux/3.8a/native.delivery/on/true'
# Rule, display version, grid arm (None for direct), expected choices before and after.
TRIALS = [(PARSER, '0.11.0', None, 'native', 'links.unknown'),
          (PARSER, '0.10.1', None, 'links.unsupported', 'links.unsupported'),
          (WRAPPER, '0.11.0', 1, 'wrapped', 'path.unknown'), (WRAPPER, '0.11.0', 0, 'path.blocked', 'path.blocked'),
          (NATIVE, '0.11.0', 3, 'native', 'wrapped'), (NATIVE, '0.11.0', 2, 'native', 'native')]


def register(record, sample):
    package = '0.20.0' if sample == 'E88b' else '0.21.0'
    require(record['package'] == package and record['node'].startswith('v26.') and
            record['system'] and record['python'] and record['utc'].endswith('+00:00'), 'package provenance')
    require(record['recorder'] == digest(HERE/'withdrawals.py') and
            record['caller'] == digest(HERE/'withdrawals.mjs'), 'caller identity')
    require(same_json(record['exit'], 0) and not record['diagnostics'], 'caller exit')
    # [LAW:verifiable-goals] Use the public tarball for the baseline, independently of the consumer runtime.
    if package == '0.20.0':
        require(record['sha256'] == '44ed0514e567cd3f98bed80f5b309316570f36ba24b3d17670fdf35a14f88d10',
                'public 0.20.0 archive')
    else:
        receipt = f"The {package} archive SHA-256 was `{record['sha256']}`"
        heading = {'E89': 'First installed comparison', 'E89b': 'Package checks'}[sample]
        sections = (HERE/'D2.3.md').read_text().split('\n## ')
        section, = [part for part in sections if part.startswith(heading+'\n')]
        require(any(line.startswith("Node "+record['node']+" passed ") and receipt in line
                    for line in section.splitlines()), 'package archive')
    rules = {rule['id']: rule for rule in record['rules']}
    require(len(rules) == len(record['rules']), 'duplicate package rules')
    return rules


def check_answer(result, expected, parser_id, client, rules, removed=None):
    parser = result['parser']
    require(parser['source'] == 'declared' and parser['product'] == 'alacritty' and
            parser['version'] == parser_id.split('/')[1] and same_json(parser['at'], int(bool(client))), 'attachment')

    def references(item, key, field, active):
        rule = rules[key]
        ref = dict(origin='published', id=key, citation=rule['citation'])
        gone = removed == key
        support = 'unknown' if gone else 'supported' if rule['supported'] else 'unsupported'
        require(item[field] == support and item['rules'] == ([] if gone else [ref]) and
                item['withdrawn'] == ([ref] if gone else []), 'rule membership '+key)
        # [LAW:verifiable-goals] Verify both reasons, including a surviving alternative route.
        if field == 'inferred':
            require(item['disposition'] == ('withdrawn' if gone else active), 'parser disposition')
        else:
            require(item['reason'] == ('rule.withdrawn' if gone else active), 'route reason')

    references(parser, parser_id, 'inferred', 'applied')
    require(result['support'] == parser['inferred'], 'parser inference lost')
    if client:
        route = result['transport']
        setting = client['allowPassthrough']
        active = 'hyperlinks' in client['features'].split(',')
        references(route['native'], 'tmux/3.8a/native.delivery/'+setting+'/'+str(active).lower(),
                   'support', 'features.measured')
        references(route['wrapped'], 'tmux/3.8a/passthrough.delivery/'+setting, 'support', 'gate.'+setting)
        require(route['route'] == {'path.blocked': 'unavailable', 'path.unknown': 'unknown'}.get(expected, expected),
                'client decision')
    elif 'transport' in result:
        raise ValueError('unexpected layer')
    if expected in ('native', 'wrapped'):
        route = [dict(kind=expected, at=0)]+([dict(kind='native', at=1)] if client else [])
        advice = dict(kind='use', encoding='osc8', route=route, text='include-url')
        audience = dict(action=expected, reason='common.'+expected)
    else:
        advice = dict(kind='fallback', cause=expected, text='plain-url')
        reason = 'unreachable' if client else expected.replace('links.', 'endpoint.')
        audience = dict(action='text', reason=reason)
    require(same_json(result['action'], advice) and result['audience'] == audience, 'unexpected advice or audience')


def trial_controls(selected):
    arms = [arm for key, _, arm, _, _ in TRIALS if not selected or selected == key]
    if not arms:
        return []
    return [build('E28b')]+([evidence('E86b')] if any(arm is not None for arm in arms) else [])


def impacts(index, caller, rules, selected=None):
    paths = trial_controls(selected)
    if not paths:
        return []
    for path in paths:
        require(caller['controls'][path] == index['sources'][path]['sha256'], 'caller control '+path)
    display, *layers = [resolve(index, path) for path in paths]
    target = {col: ('sample', 'https://synthetic.invalid/id') for col in range(2, 7)}
    require(list(link_cells(display).values()) == [{}, target], 'display treatment')
    if layers:
        live, = layers
        require(caller['inputs']['payload'] == live['frame'], 'audience payload')
        observations = list(grid(live))
    checked = []
    for i, (trial, request, result) in enumerate(zip(TRIALS, caller['inputs']['cases'], caller['trials'], strict=True)):
        key, engine, arm, first, second = trial
        if selected and key != selected:
            continue
        version, = [run['version'] for run in display['runs'] if run['version'].split()[1] == engine]
        treatment = dict(id=key, identity=version)
        if arm is not None:
            row = live['rows'][arm]
            term, _, _, features = row['before']['client'].split('|')
            treatment['client'] = dict(version=live['version'], binary=live['binary'], term=term, features=features,
                                       request=row['request'] or 'default', visible=True, allowPassthrough=row['setting'])
            observed = observations[arm]
            require(observed['exact_bytes'] and observed['native'] == ('linked' if row['request'] else 'plain') and
                    observed['wrapped'] == ('linked' if row['setting'] == 'on' else 'absent'), 'grid treatment')
        require(same_json(request, treatment), 'wrong client or withdrawal')
        require(result['retained'] is True and result['register'] is True and result['status'] == ['closed']*2,
                'history or cleanup')
        for name, answer in [('before', first), ('after', second)]:
            check_answer(result[name], answer, 'alacritty/'+engine+'/osc8.parser',
                         request.get('client'), rules, key if name == 'after' else None)
        if first == second:
            require(same_json(result['before'], result['after']), 'neighbour changed')
        checked.append(dict(trial=i, rule=key, before=first, after=second))
    return checked
