"""Present host observations to an installed renderer, then drive real PTYs."""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe import HOSTS, ROOT, digest, environment, save

SOURCE = ROOT/'evidence/E100.json'


def targets():
    measured = json.loads(SOURCE.read_bytes())
    for row in measured['rows']:
        if row['name'] != 'plain':
            continue
        host = row['host']
        hops = []
        if host == 'screen':
            hops.append(dict(kind='screen', profile='E04', version=measured['screen'].split()[2]))
        elif host != 'direct':
            term, window, pane, features = row['writer']['before'].split('|')
            hops.append(dict(kind='tmux', client=dict(version=measured['tmux'], term=term,
                features=features, visible=window == pane == '1', binary=measured['binaries']['tmux'],
                request='hyperlinks', allowPassthrough='off')))
        yield dict(host=host, target=dict(output=dict(kind='tty'), env=dict(TERM=row['pane_term']),
            path=dict(hops=hops, end='display'), build=dict(product='xterm.js', version=measured['observer']['engine'])))


def installed(node, version, archive, package, path, *, method, name, question='Q03.1', extra=None):
    caller = Path(name+'.mjs')
    cases = list(targets())
    result = subprocess.run([node, caller], text=True, input=json.dumps(dict(cases=cases, extra=extra)),
                            check=True, timeout=8, capture_output=True)
    if result.stderr:
        raise ValueError('caller diagnostics')
    answers = json.loads(result.stdout)
    data = dict(question=question, method=method, package=package, node=version, sha256=archive,
                caller=digest(caller), recorder=digest(Path(sys.argv[0])), source=digest(SOURCE),
                adapter=digest(Path(__file__)), inputs=cases, exit=result.returncode, **environment())
    save(path, data, answers, node)


if __name__ == '__main__':
    installed(*sys.argv[1:], name='shapes', method='M03.3')
