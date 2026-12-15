"""Record complete logger bytes and machine output, independently parsed at each destination."""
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

GRID = ROOT / 'foundations/transport/grid.mjs'


def run(node, manifest, route):
    with tempfile.TemporaryDirectory() as path, ExitStack() as readers, ExitStack() as writers:
        home = Path(path)
        local = home / 'package.json'
        local.write_text(json.dumps(manifest))
        log = home / 'caller.json'
        out = sink(readers, writers, route == 'reverse')
        err = out if route == 'merged' else sink(readers, writers, route == 'split')
        env = {'HOME': path, 'TERM': 'xterm-256color'}
        if route == 'ci':
            env['CI'] = '1'
        start = monotonic_ns()
        with subprocess.Popen([node, 'adopt-cli.mjs', local, log, route], env=env,
                              stdin=subprocess.DEVNULL, stdout=out[1], stderr=err[1], start_new_session=True) as child:
            try:
                writers.close()
                drain({fd: meta for fd, _, meta in (out, err)}, start, home)
                child.wait(timeout=5)
            finally:
                if child.poll() is None:
                    child.kill()
        data = dict(route=route, manifest=manifest, stdout=out[2], stderr=None if err is out else err[2],
                    result=json.loads(log.read_bytes()), exit=child.returncode)
        if data['stderr']:
            line = json.dumps(dict(hex=err[2]["utf8"].encode().hex(), inspectGrid=True))
            data['terminal'] = json.loads(subprocess.check_output([node, GRID], input=(line+'\n').encode(), timeout=5))
            data['text'] = json.loads(subprocess.check_output([node, ROOT / 'display/adopt-grid.mjs'], timeout=5,
                         input=json.dumps([[{"hex": err[2]["utf8"].encode().hex()}]]).encode()))[0][0]['rows']
        return data


if __name__ == '__main__':
    node, version, sha, package, dest = sys.argv[1:]
    field = ROOT/'evidence/E15.json'
    cases = json.loads(field.read_bytes())['cases']
    record = dict(question="Q20.1", method="M20.2", utc=datetime.now(timezone.utc).isoformat(),
                  package=package, sha256=sha, node=version, python=platform.python_version(), system=platform.platform(),
                  recorder=digest(HERE), logger=digest(Path("adopt-cli.mjs")), grid=digest(GRID), source=digest(field),
                  helper=digest(ROOT/'npm_field.py'), observer=digest(ROOT/'display/adopt-grid.mjs'), engine=json.loads((ROOT/'display/node_modules/@xterm/headless/package.json').read_bytes())['version'])
    record["trials"] = [run(node, cases['pipes/'+name]['request']['manifest'], route)
                        for name in ['clean', 'missing'] for route in ['split', 'reverse', 'pipes', 'ci', 'pager', 'merged']]
    with open(dest, 'x') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
