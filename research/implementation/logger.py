"""M20.3b. Cross producer TTY, CI, real pager and formatter independently."""
from contextlib import ExitStack
from datetime import datetime, timezone
import itertools
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
GRID = ROOT/'display/logger.mjs'
sys.path[:0] = [str(ROOT), str(HERE.parent)]
from npm_field import digest, sink, drain, executable
from colour_path import display, LESS


def trial(node, cli, logger=False, tty=False, ci=False, paged=False, raw=False, alias=False, spare=False, ok=False):
    start = monotonic_ns()
    with tempfile.TemporaryDirectory() as folder, ExitStack() as readers, ExitStack() as writers:
        root = Path(folder)
        manifest = root/'package.json'
        manifest.write_text(json.dumps(dict(dependencies={} if ok else {'tc-absent': '2.0.0'})))
        meta = root/'trial.json'
        out = sink(readers, writers, False)
        err = out if alias else sink(readers, writers, tty)
        ends = {'report': out}
        if not alias:
            ends['human'] = err
        if spare:
            ends['spare'] = sink(readers, writers, True)
        extra = (ends['spare'][1],) if spare else ()
        pager = dict(kind='less', output='tty', options=['-FRX'], version='668') if paged else None
        launch = dict(logger=logger, pager=pager, raw=raw, alias=alias, spare=extra[0] if spare else None)
        env = dict(TERM='xterm-256color')
        if ci:
            env.update(CI='1')
        args = [node, 'logger.mjs', cli, manifest, meta, json.dumps(launch)]
        with subprocess.Popen(args, env=dict(env, HOME=folder), stdin=subprocess.DEVNULL, stdout=out[1],
                              stderr=err[1], start_new_session=True, pass_fds=extra) as child:
            try:
                writers.close()
                drain({fd: info for fd, _, info in ends.values()}, start, root)
                child.wait(timeout=5)
            finally:
                if child.poll() is None:
                    child.kill()
        sinks = {key: value for key, (_, _, value) in ends.items()}
        if not meta.exists():
            raise ValueError(sinks)
        stage = display(sinks['human']['utf8'].encode(), pager['options'], folder) if pager else None
        data = dict(**json.loads(meta.read_bytes()), sinks=sinks, env=env, launch=launch, pager=stage,
                    manifest=json.loads(manifest.read_bytes()), exit=child.returncode, elapsed=monotonic_ns()-start)
    return dict(data, cleaned=not root.exists())


def collect(node, version, archive, package):
    start = monotonic_ns()
    cli = executable('npm')
    npm = cli.parent.parent
    tools = {key: digest(npm/key) for key in ('lib/utils/display.js', 'lib/utils/format.js', 'node_modules/proc-log/lib/index.js')}
    record = dict(question='Q20.1', method='M20.3b', utc=datetime.now(timezone.utc).isoformat(), package=package,
                  sha256=archive, node=version, system=platform.platform(), python=platform.python_version(),
                  npm=json.loads((npm/'package.json').read_bytes())['version'], tools=tools, recorder=digest(HERE),
                  caller=digest(Path('logger.mjs')), helper=digest(ROOT/'npm_field.py'), observer=digest(GRID),
                  stage=digest(HERE.with_name('colour_path.py')), engine=json.loads(
                      (ROOT/'display/node_modules/@xterm/headless/package.json').read_bytes())['version'],
                  less=subprocess.check_output([LESS, '--version'], text=True).splitlines()[0])
    rows = [trial(node, cli, logger=logger, tty=True, raw=True) for logger in (False, True)]
    rows += [trial(node, cli, *args) for args in itertools.product((False, True), repeat=4)]
    rows += [trial(node, cli, logger=True, alias=True, spare=spare) for spare in (False, True)]
    rows.append(trial(node, cli, ok=True))
    frames = [r['pager']['output'] if r['pager'] else
              r['sinks'].get('human', r['sinks'].get('spare', {})).get('utf8', '').encode().hex() for r in rows]
    frames.append((b'[there]END' + b'\r\n'*24).hex())
    grids = subprocess.run([node, GRID], input=json.dumps(frames).encode(), stdout=subprocess.PIPE,
                           check=True, timeout=10)
    record.update(rows=rows, grids=json.loads(grids.stdout), removed=all(r['cleaned'] for r in rows),
                  exit=grids.returncode, elapsed_ns=monotonic_ns()-start)
    return record


if __name__ == '__main__':
    data = collect(*sys.argv[1:-1])
    with open(sys.argv[-1], 'x') as handle:
        print(json.dumps(data, indent=1), file=handle)
