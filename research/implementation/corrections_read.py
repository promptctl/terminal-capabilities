"""Reconstruct M28.4 from the historical targets without the recorder or npm package."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from diagnostics_read import require, same_json


def control(request, source, op, index):
    target = request['target']
    facts = target['observations']
    base = source['observations']
    require(same_json(dict(target, observations=facts[:len(base)]), source) and
            same_json(request['index'], index) and request['op'] == op, 'historical input')
    if op == 'input.raw':
        require(same_json(facts[2:4], [dict(base[0], operation='input.line'),
                                      dict(base[1], operation='input.line', value='allow')]), 'line access')
    require(same_json(request['challenges'], dict(unrelated=len(facts)-3, stale=len(facts)-2,
                                                  witnessed=len(facts)-1)), 'challenge indices')
    claim = facts[index]
    require(len(facts) == (7 if op == 'input.raw' else len(base) + 3) and same_json(facts[-3:], [
        dict(claim, operation='glyph'), dict(claim, scope=dict(source['scope'], generation=0)),
        dict(claim, when='after', kind='effect', value='succeeded')]), 'challenge inputs')
    if op == 'input.raw':
        require(same_json(request['skip'], [base[0], dict(base[1], value='allow'), *facts[2:]]), 'raw grant')
    if op == 'underline.curly':
        require(same_json(request['skip'], [*facts, dict(claim, operation=op)]), 'direct style')
    return facts


def evidence(report, facts, before, after):
    rows = []
    discarded = [i for i in range(len(facts)) if i not in before + after]
    for i, fact in enumerate(facts):
        scope = dict(target='local-1', recipient='local-2', generation=fact['scope']['generation'])
        status = ('applicable' if i in before else 'post-action' if i in after else
                  'other-generation' if scope['generation'] != 1 else 'other-operation')
        rows.append(dict(fact, index=i, scope=scope, disposition=status))
    return (same_json(report['scope'], dict(target='local-1', recipient='local-2', generation=1))
            and same_json(report['evidence'], rows) and same_json(report['before'], before)
            and same_json(report['after'], after) and same_json(report['discarded'], discarded))


def decision(side, op, facts, index, text, action, positive):
    report, direct = side['report'], side['direct']
    alternative = facts[index]['operation']
    primary = 'supported' if op == 'input.raw' else 'unknown'
    expected = 'supported' if positive else 'unsupported'
    enabled = [index, 3] if op == 'input.raw' else [index]
    before = [0, 1, *enabled] if op == 'input.raw' else enabled
    after = [len(facts) - 1]
    observations = list(facts)
    observations[index] = dict(facts[index], value=positive)
    reason = dict(rule='support.present' if positive else 'support.absent', evidence=[index])
    reasons = [reason]
    expected_action = dict(kind=action)
    if op == 'input.raw' and positive:
        reasons.insert(0, dict(rule='input.declared', evidence=[3]))
        expected_action.update(encoding='input.line', binding=dict(kind='declared'))
    if op == 'underline.curly':
        expected_action.update(dict(encoding=alternative) if positive else dict(text='plain'))
    if not positive:
        expected_action['cause'] = 'support.absent'
    missing = dict(rule='support.missing', evidence=[])
    primary_reasons = {
        'input.raw': [dict(rule='input.denied', evidence=[1]), dict(rule='support.present', evidence=[0])],
        'underline.curly': [missing],
        'hyperlink': [dict(rule='links.unknown', evidence=[]), missing, dict(rule='activation.unknown', evidence=[])]
    }[op]
    fallback = dict(kind='fallback', text=text, cause=primary_reasons[0]['rule'])
    if text == 'cooked':
        fallback['binding'] = dict(kind='declared')
    related = [dict(operation=alternative, support=expected, before=enabled, after=after, reasons=reasons, usable=positive)]
    if op == 'underline.curly':
        related.insert(0, dict(operation='text', support='unknown', before=[], after=[], reasons=[missing], usable=True))
    advice = report['advice']
    return (side['same'] is True and advice['operation'] == op and advice['support'] == primary
            and report['observedSupport'] == primary and same_json(advice['reasons'], primary_reasons)
            and same_json(advice['action'], fallback) and direct['operation'] == alternative
            and same_json(direct['action'], expected_action) and direct['support'] == expected
            and evidence(report, observations, before, after)
            and same_json(direct['reasons'], reasons) and same_json(report['related'], related))


def read(record):
    require((record['question'], record['method'], record['package']) == ('Q28.1', 'M28.4', '0.18.0'), 'registration')
    require(record['node'].startswith('v26.') and re.fullmatch('[0-9a-f]{64}', record['sha256'])
            and record['utc'] and record['system'] and record['python'] and record['diagnostics'] == ''
            and same_json(record['exit'], 0), 'run')
    for key, path in [('caller', 'corrections.mjs'), ('recorder', 'corrections.py')]:
        require(record[key] == sha256((HERE/path).read_bytes()).hexdigest(), path)
    sources = {}
    for key in ('E80', 'E81'):
        data = (HERE.parent/'evidence'/f'{key}.json').read_bytes()
        require(record['controls'][key] == sha256(data).hexdigest(), key)
        for row in json.loads(data)['rows']:
            sources[row['job'], row['name']] = row['target']
    cases = [('span', 'control', 'underline.curly', 1, ('underline.single', 'use'), ('plain', 'fallback')),
             ('text', 'yes', 'hyperlink', 0, ('plain-url', 'write'), ('reroute', 'reroute')),
             ('keyboard', 'deny', 'input.raw', 2, ('cooked', 'use'), ('unavailable', 'decline'))]
    results = {}
    for row, (job, name, op, index, start, end) in zip(record['rows'], cases, strict=True):
        facts = control(row['request'], sources[job, name], op, index)
        result = row['result']
        first, last = result['before'], result['after']
        old, new = first['report'], last['report']
        change = dict(previous=old['evidence'][index], replacement=new['evidence'][index])
        checks = dict(initial=decision(first, op, facts, index, *start, True),
                      corrected=decision(last, op, facts, index, *end, False),
                      history=old['corrections'] == [] and same_json(new['corrections'], [change])
                      and same_json(new['original'], old['advice']) and same_json(old['original'], old['advice'])
                      and all(result[k] is True for k in ('stable', 'immutable', 'original')),
                      private='private-' not in json.dumps(result),
                      rejected=same_json(result['refused'], {name: dict(index=i, rejected=True)
                          for name, i in row['request']['challenges'].items()}))
        if job == 'text':
            checks['delivery'] = [[side[k]['kind'] for k in ('progress', 'preview')] for side in (first, last)] == [
                ['in-band', 'text'], ['skip', 'skip']]
        else:
            skip = result['skipped']
            report = skip['report']
            checks['skipped'] = (skip['refused'] is True
                                 and evidence(report, row['request']['skip'], [6] if job == 'span' else [0, 1], [])
                                 and report['advice']['action']['kind'] == 'use'
                                 and report['advice']['action']['encoding'] == op
                                 and not any(item['operation'] == facts[index]['operation'] for item in report['related']))
        if job == 'keyboard':
            checks['picker'] = (same_json(first['picker'], dict(kind='line', capability=old['advice'],
                                                              binding=dict(kind='declared')))
                                and same_json(last['picker'], dict(kind='blocked', capability=new['advice'])))
        results[job] = checks
    return results


if __name__ == '__main__':
    results = read(json.loads(Path(sys.argv[1]).read_bytes()))
    for name, checks in results.items():
        print(name, checks)
    sys.exit(0 if all(all(row.values()) for row in results.values()) else 1)
