"""Read the 0.15.0 decisions without importing the recorder or the detector."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def require(ok, control):
    if not ok:
        raise ValueError(control)


def read(record, release, number):
    require(record['question'] == f'Q{number}.1' and record['method'] == f'M{number}.1', 'registration')
    require(record['package'] == release['package'] == '0.15.0' and record['sha256'] == release['sha256']
            and record['node'] == release['node'] == 'v26.15.0', 'release')
    for key, file in [('caller', 'delegation.mjs'), ('recorder', 'delegation.py')]:
        require(record[key] == sha256((HERE/file).read_bytes()).hexdigest(), file)
    require(record['exit'] == 0 and record['diagnostics'] == '' and record['cleaned'] is True, 'run')
    scope = dict(target='private-writer', recipient='private-display', generation=1)
    rows = {}
    # [LAW:behavior-not-structure] Establish which interventions actually ran before looking at answers.
    for row in record['rows']:
        target = row['target']
        key = row['name']
        require(key not in rows and target['scope'] == scope and target['output'] == {'kind': 'tty'}
                and target['path'] == 'direct', 'writer')
        for fact in target['observations']:
            require(fact['scope'] == scope and fact['when'] == 'before' and fact['source'] == 'host'
                    and set(fact) == {'scope', 'when', 'source', 'operation', 'value', 'kind'}, 'fact')
        rows[key] = row
    return rows


def treatment(row, job, facts, **other):
    target = row['target']
    actual = [(f['operation'], f['kind'], f['value']) for f in target['observations']]
    extras = {k: v for k, v in target.items() if k not in ('scope', 'output', 'path', 'observations')}
    require(row['job'] == job and json.dumps(actual) == json.dumps(facts) and extras == other,
            'changed treatment ' + row['name'])
    return row['result']


def span(record, release):
    rows = read(record, release, 27)
    declared = ['hyperlink', 'underline.single', 'underline.colour']
    names = ['control', 'unseeded', *declared, 'no-build', 'no-hint', 'neither', 'older']
    require(list(rows) == names, 'span matrix')
    choices = {}
    for name, row in rows.items():
        ops = declared if name == 'control' else [name] if name in declared else []
        hints = {'env': {} if name in ('no-hint', 'neither') else {'COLORTERM': 'truecolor'}}
        if name not in ('no-build', 'neither'):
            hints['build'] = dict(product='alacritty', version='0.10.1' if name == 'older' else '0.11.0')
        result = treatment(row, 'span', [(op, 'support', True) for op in ops], **hints)
        link = result['hyperlink']
        choices[name] = dict(link=link['action']['text'] if link['action']['kind'] == 'fallback'
                             else link['action']['encoding'] + '/' + link['action']['text'], support=link['support'],
                             colour=choice(result['colour']['action']), line=choice(result['underline.curly']['action']),
                             ink=choice(result['underline.colour']['action']))
    original = release['result'][0]['initial']
    control = rows['control']['result']
    for op, field in [('colour', 'depth'), ('underline.curly', 'style'), ('underline.colour', 'lineColour')]:
        require(control[op]['action'] == original[field], 'E78 ' + field)
    return choices


def choice(action):
    return action['encoding'] if action['kind'] == 'use' else action['text']


def alternatives(record, release):
    rows = read(record, release, 28)
    text = {'unknown': [], 'yes': [True], 'no': [False], 'conflict': [True, False]}
    keyboard = ['absent', 'allow', 'deny']
    require(list(rows) == [*text, *keyboard], 'fallback matrix')
    choices = {}
    for name, values in text.items():
        result = treatment(rows[name], 'text', [('text', 'support', value) for value in values])
        choices[name] = {k: result[k]['text' if k in ('italic', 'link') else 'kind']
                         for k in ('prose', 'italic', 'link', 'preview', 'progress')}
    for name in keyboard:
        facts = [('input.raw', 'support', True)]
        if name != 'absent':
            facts.append(('input.raw', 'permission', name))
        result = treatment(rows[name], 'keyboard', facts)
        choices[name] = dict(raw=choice(result['raw']), keyboard=result['keyboard'], mouse=result['mouse']['kind'])
    return choices


if __name__ == '__main__':
    control, first, second = [json.loads(Path(path).read_bytes()) for path in sys.argv[1:]]
    for result in [span(first, control), alternatives(second, control)]:
        for case, actions in result.items():
            print(case, actions)
