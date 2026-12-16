"""M28.4. Add known ineligible claims to the captured E80 and E81 targets."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from delegation import digest

FILES = [HERE.parents[1]/'evidence'/f'E{i}.json' for i in (80, 81)]


def cases():
    sources = {(row['job'], row['name']): row['target'] for path in FILES
               for row in json.loads(path.read_bytes())['rows']}
    for name, key, op, index in [('span', 'control', 'underline.curly', 1),
                                 ('text', 'yes', 'hyperlink', 0),
                                 ('keyboard', 'deny', 'input.raw', 2)]:
        target = sources[name, key]
        facts = target['observations']
        if name == 'keyboard':
            facts.extend([dict(facts[0], operation='input.line'),
                          dict(facts[1], operation='input.line', value='allow')])
        claim = facts[index]
        challenges = dict(unrelated=len(facts), stale=len(facts)+1, witnessed=len(facts)+2)
        facts.extend([dict(claim, operation='glyph'),
                      dict(claim, scope=dict(claim['scope'], generation=0)),
                      dict(claim, when='after', kind='effect', value='succeeded')])
        row = dict(target=target, op=op, index=index, challenges=challenges)
        if name == 'span':
            row['skip'] = facts + [dict(claim, operation=op)]
        elif name == 'keyboard':
            row['skip'] = [facts[0], dict(facts[1], value='allow'), *facts[2:]]
        yield row


if __name__ == '__main__':
    node, version, sha, package, dest = sys.argv[1:]
    inputs = list(cases())
    caller = Path('corrections.mjs')
    run = subprocess.run([node, caller], input=json.dumps(inputs), text=True, capture_output=True,
                         timeout=10, check=True)
    rows = [dict(request=request, result=result)
            for request, result in zip(inputs, json.loads(run.stdout), strict=True)]
    record = dict(question='Q28.1', method='M28.4', utc=datetime.now(timezone.utc).isoformat(),
                  package=package, sha256=sha, node=version, python=platform.python_version(),
                  system=platform.platform(), recorder=digest(HERE), caller=digest(caller),
                  controls={p.stem: digest(p) for p in FILES}, rows=rows, exit=run.returncode, diagnostics=run.stderr)
    with open(dest, 'x') as dest:
        json.dump(record, dest, indent=2)
        dest.write('\n')
