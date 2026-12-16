"""M28.2. Observe each distinct kernel sink, including a real 2>&1."""
from contextlib import ExitStack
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
sys.path.insert(0, str(ROOT))
from npm_field import digest, sink, drain


def run(node, label, layout, known, alternate=True):
    with tempfile.TemporaryDirectory() as path, ExitStack() as readers, ExitStack() as writers:
        home = Path(path)
        log = home / 'caller.json'
        out = sink(readers, writers, False)
        err = out if layout == 'alias' else sink(readers, writers, layout == 'terminal')
        endpoints = {'report': out}
        if err is not out:
            endpoints['diagnostic'] = err
        specs = [dict(role='machine', fd=1, sink='report'),
                 dict(role='pager' if layout == 'pager' else 'human', fd=2)]
        if known:
            specs[1]['sink'] = 'report' if err is out else 'diagnostic'
        extra = ()
        if alternate:
            spare = endpoints['alternate'] = sink(readers, writers, True)
            extra = (spare[1],)
            specs.append(dict(role='human', fd=spare[1], sink='alternate'))
        start = monotonic_ns()
        with subprocess.Popen([node, 'diagnostics.mjs', log, json.dumps(specs)], stdin=subprocess.DEVNULL,
                              stdout=out[1], stderr=err[1], pass_fds=extra, start_new_session=True) as child:
            try:
                writers.close()
                drain({fd: meta for fd, _, meta in endpoints.values()}, start, home)
                child.wait(timeout=5)
            finally:
                if child.poll() is None:
                    child.kill()
        sinks = {name: info for name, (_, _, info) in endpoints.items()}
        trial = dict(name=label, sinks=sinks, exit=child.returncode, **json.loads(log.read_bytes()))
        if layout == 'pager':
            trial['received'] = subprocess.run(['/usr/bin/less', '-R'], input=err[2]['utf8'].encode(),
                                               env={'TERM': 'xterm'}, capture_output=True,
                                               check=True, timeout=5).stdout.decode()
    return dict(trial, cleaned=not home.exists())


if __name__ == '__main__':
    node, version, sha, package, dest = sys.argv[1:]
    cases = [('terminal', 'terminal', True), ('pager', 'pager', True), ('alias', 'alias', True),
             ('hidden split', 'pipe', False), ('hidden shared', 'alias', False), ('decline', 'alias', False, False)]
    record = dict(question='Q28.1', method='M28.2', utc=datetime.now(timezone.utc).isoformat(),
                  package=package, sha256=sha, node=version, python=platform.python_version(), system=platform.platform(),
                  pager=subprocess.check_output(['/usr/bin/less', '--version'], text=True).splitlines()[0],
                  recorder=digest(HERE), caller=digest(Path('diagnostics.mjs')), helper=digest(ROOT/'npm_field.py'),
                  trials=[run(node, *case) for case in cases])
    with open(dest, 'x') as handle:
        json.dump(record, handle, indent=2)
        handle.write('\n')
