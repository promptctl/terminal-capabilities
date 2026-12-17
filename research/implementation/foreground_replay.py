"""M13.11c. Vary one writer observation on fresh, independently measured frames."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from colour_records import digest

GRID = ROOT/'display/marker.mjs'


def inputs(data):
    win = data['E96']
    for row in win['cases']:
        if row['app'] == 'windows-terminal':
            yield row['case'], row['child']
    for key in ('E97b', 'E98'):
        yield data[key]['child']['case'], data[key]['child']


def trials(data):
    for name, child in inputs(data):
        for phase, item in enumerate(child['samples']):
            for arm in ('measured', 'changed', 'withheld'):
                if child['system'] == 'Windows':
                    facts = dict(platform='windows')
                    flags = child['active']['output']
                    if arm != 'withheld':
                        facts.update(mode=dict(status='read', flags=flags if arm == 'measured' else flags & ~4))
                else:
                    facts = dict(platform='posix')
                    if child.get('wsl'):
                        facts['transport'] = 'wsl'
                    if arm != 'withheld':
                        facts['isTTY'] = child['tty'][1] if arm == 'measured' else False
                yield dict(name=f'{name}/{phase}/{arm}', facts=facts, grid=item['writer']['grid'],
                           frame=item['writer']['bytes'])


def collect(node, version, archive, package):
    start = monotonic_ns()
    paths = {k: ROOT/'evidence'/f'{k}.json' for k in ('E96', 'E97b', 'E98')}
    data = dict(utc=datetime.now(timezone.utc).isoformat(), node=version, question='Q13.1', method='M13.11c',
                python=platform.python_version(), system=platform.platform(), package=package, sha256=archive,
                recorder=digest(HERE), caller=digest(Path('foreground.mjs')), sources={k: digest(p) for k,p in paths.items()},
                env=dict(TERM='xterm-256color'), observer=digest(GRID),
                engine=json.loads((ROOT/'display/node_modules/@xterm/headless/package.json').read_bytes())['version'])
    cases = list(trials({key: json.loads(path.read_bytes()) for key, path in paths.items()}))
    caller = Path('foreground.mjs').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run([node, caller], cwd=tmp, input=json.dumps(cases).encode(),
                                env=data['env'], check=True, capture_output=True, timeout=10)
        decisions = json.loads((Path(tmp)/'decisions.json').read_bytes())
        frames, position = [], 0
        for case, decision in zip(cases, decisions, strict=True):
            end = position + decision['length']
            frames.append(dict(grid=case['grid'], bytes=result.stdout[position:end].hex()))
            position = end
        if position != len(result.stdout) or result.stderr:
            raise ValueError('Unattributed output')
        observer = subprocess.run([node, GRID], input=json.dumps(frames).encode(), capture_output=True,
                                  check=True, timeout=10)
        data.update(decisions=decisions, received=result.stdout.hex(), grids=json.loads(observer.stdout),
                    observer_exit=observer.returncode, exit=result.returncode)
    return dict(data, elapsed_ns=monotonic_ns()-start, removed=not Path(tmp).exists())


if __name__ == '__main__':
    result = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as handle:
        print(json.dumps(result, indent=1), file=handle)
