"""M29.1. Compare installed choices with the registered treatments and the two controls."""
from claim_sources import build, evidence, resolve
from link_records import HERE, digest, require, same_json, link_cells
from tmux_grid_read import read as grid

PARSER = 'alacritty/0.11.0/osc8.parser'
WRAPPER = 'tmux/3.8a/passthrough.delivery/on'
NATIVE = 'tmux/3.8a/native.delivery/on/true'
# Rule, grid arm (None for a direct display), expected first decision, expected second decision.
TRIALS = [(PARSER, None, 'native', 'links.unknown'), (PARSER, None, 'links.unsupported', 'links.unsupported'),
          (WRAPPER, 1, 'wrapped', 'path.unknown'), (WRAPPER, 0, 'path.blocked', 'path.blocked'),
          (NATIVE, 3, 'native', 'wrapped'), (NATIVE, 2, 'native', 'native')]


def register(record, package, study):
    require(record['package'] == package and record['node'].startswith('v26.') and
            record['system'] and record['python'] and record['utc'].endswith('+00:00'), 'package provenance')
    require(record['recorder'] == digest(HERE/'withdrawals.py') and
            record['caller'] == digest(HERE/'withdrawals.mjs'), 'caller identity')
    require(same_json(record['exit'], 0) and not record['diagnostics'], 'caller exit')
    require(any('The '+package+' archive SHA-256 was '+"`"+record['sha256']+"`" in line
                for line in (HERE/study).read_text().splitlines()), 'package archive')
    rules = {rule['id']: rule for rule in record['rules']}
    require(len(rules) == len(record['rules']), 'duplicate package rules')
    return rules


def check_answer(result, expected, parser_id, client, rules, removed=None):
    parser = result['parser']
    require(parser['source'] == 'declared' and parser['product'] == 'alacritty' and
            parser['version'] == parser_id.split('/')[1] and same_json(parser['at'], int(bool(client))), 'attachment')

    def references(item, key, field):
        rule = rules[key]
        ref = dict(origin='published', id=key, citation=rule['citation'])
        gone = removed == key
        support = 'unknown' if gone else 'supported' if rule['supported'] else 'unsupported'
        require(item[field] == support and item['rules'] == ([] if gone else [ref]) and
                item['withdrawn'] == ([ref] if gone else []), 'rule membership '+key)
        if gone:
            require(item.get('disposition') == 'withdrawn' if field == 'inferred'
                    else item.get('reason') == 'rule.withdrawn', 'missing withdrawal reason')

    references(parser, parser_id, 'inferred')
    require(result['support'] == parser['inferred'], 'parser inference lost')
    if client:
        route = result['transport']
        setting = client['allowPassthrough']
        active = 'hyperlinks' in client['features'].split(',')
        references(route['native'], 'tmux/3.8a/native.delivery/'+setting+'/'+str(active).lower(), 'support')
        references(route['wrapped'], 'tmux/3.8a/passthrough.delivery/'+setting, 'support')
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


def impacts(index, caller, rules, selected=None):
    if selected and selected not in (PARSER, WRAPPER, NATIVE):
        return []
    files = [evidence('E86b'), build('E28b')]
    require(caller['controls'] == {p: index['sources'][p]['sha256'] for p in files}, 'caller controls')
    display = resolve(index, files[1])
    require([len(span) for span in link_cells(display).values()] == [0, 5], 'display treatment')
    if selected != PARSER:
        live = resolve(index, files[0])
        require(caller['inputs']['payload'] == live['frame'], 'audience payload')
        observations = list(grid(live))
    checked = []
    for i, (trial, request, result) in enumerate(zip(TRIALS, caller['inputs']['cases'], caller['trials'], strict=True)):
        key, arm, first, second = trial
        if selected and key != selected:
            continue
        version = display['runs'][0 if i == 1 else 1]['version']
        treatment = dict(id=key, identity=version)
        if arm is not None:
            row = live['rows'][arm]
            term, _, _, features = row['before']['client'].split('|')
            treatment['client'] = dict(version=live['version'], binary=live['binary'], term=term, features=features,
                                       request=row['request'] or 'default', visible=True, allowPassthrough=row['setting'])
            observed = observations[arm]
            require(observed['native'] == ('linked' if row['request'] else 'plain') and
                    observed['wrapped'] == ('linked' if row['setting'] == 'on' else 'absent'), 'grid treatment')
        require(same_json(request, treatment), 'wrong client or withdrawal')
        require(result['retained'] is True and result['register'] is True and result['status'] == ['closed']*2,
                'history or cleanup')
        for name, answer in [('before', first), ('after', second)]:
            check_answer(result[name], answer, 'alacritty/'+version.split()[1]+'/osc8.parser',
                         request.get('client'), rules, key if name == 'after' else None)
        if first == second:
            require(same_json(result['before'], result['after']), 'neighbour changed')
        checked.append(dict(trial=i, rule=key, before=first, after=second))
    return checked
