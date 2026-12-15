"""Collect M27.1 and M28.1 using an offline archive and an isolated caller."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


def cases():
    scope = dict(target='private-writer', recipient='private-display', generation=1)

    def fact(op, value=True, kind='support'):
        return dict(operation=op, kind=kind, value=value, when='before', source='host', scope=scope)

    def row(job, name, facts, **extra):
        return dict(job=job, name=name, target=dict(output=dict(kind='tty'), path='direct',
                    scope=scope, observations=facts, **extra))

    def span(name, facts, version='0.11.0', hint=True):
        build = dict(build=dict(product='alacritty', version=version)) if version else {}
        return row('span', name, facts, env={'COLORTERM': 'truecolor'} if hint else {}, **build)

    facts = [fact(op) for op in ('hyperlink', 'underline.single', 'underline.colour')]
    yield span('control', facts)
    yield span('unseeded', [])
    for item in facts:
        yield span(item['operation'], [item])
    yield span('no-build', [], version=None)
    yield span('no-hint', [], hint=False)
    yield span('neither', [], version=None, hint=False)
    yield span('older', [], version='0.10.1')
    for name, values in [('unknown', []), ('yes', [True]), ('no', [False]), ('conflict', [True, False])]:
        yield row('text', name, [fact('text', value) for value in values])
    for grant in (None, 'allow', 'deny'):
        permission = [fact('input.raw', grant, 'permission')] if grant else []
        yield row('keyboard', grant or 'absent', [fact('input.raw'), *permission])


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    archive, span_output, fallback_output = map(Path, sys.argv[1:])
    caller = Path(__file__).with_suffix('.mjs')
    inputs = list(cases())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/'package.json').write_text('{"private":true}')
        shutil.copy(caller, root)
        subprocess.run(['npm', 'install', '--offline', '--ignore-scripts', '--no-audit', '--no-fund',
                        archive.resolve()], cwd=root, check=True, timeout=30, stdout=subprocess.DEVNULL)
        package = json.loads((root/'node_modules/terminal-capabilities/package.json').read_bytes())
        node = subprocess.check_output(['node', '-v'], text=True).strip()
        run = subprocess.run(['node', caller.name], input=json.dumps(inputs), text=True,
                             cwd=root, capture_output=True, timeout=10, check=True)
        results = json.loads(run.stdout)
    # [LAW:verifiable-goals] Retain both sides of each call and cleanup before any interpretation.
    record = dict(utc=datetime.now(timezone.utc).isoformat(), package=package['version'], sha256=digest(archive),
                  node=node, system=platform.platform(), python=platform.python_version(), caller=digest(caller),
                  recorder=digest(Path(__file__)), exit=run.returncode, diagnostics=run.stderr, cleaned=not root.exists())
    rows = [dict(**row, result=result) for row, result in zip(inputs, results, strict=True)]
    for output, number, jobs in [(span_output, '27', ['span']), (fallback_output, '28', ['text', 'keyboard'])]:
        with output.open('x') as stream:
            json.dump(dict(record, question=f'Q{number}.1', method=f'M{number}.1',
                           rows=[row for row in rows if row['job'] in jobs]), stream, indent=2)
            stream.write('\n')
