"""Read the actual application PTY flags independently from the outer host study."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(data):
    require(data['removed'] and data['question'] == 'Q17.1' and data['method'] == 'M17.2c', 'cleanup')
    source = ROOT/'evidence/E61d.json'
    for name, file in [('recorder',ROOT/'implementation/ink_flags.py'),('app',ROOT/'display/key-events-app.mjs'),
                       ('source',source),('lock',ROOT/'ink/package-lock.json')]:
        require(data[name] == sha256(file.read_bytes()).hexdigest(), 'provenance')
    runs = json.loads(source.read_bytes())['runs']
    result = {}
    require(len(data['trials']) == 2, 'route count')
    for trial in data['trials']:
        route = trial['route']
        require('failure' not in trial and trial['closed'] and trial['owner'] == trial['exit'] == 0, 'teardown')
        events = trial['events']
        require(events[0]['input'] == 'x' and events[-1]['key']['escape'] and
                any(e['input']=='z' and e['key']['ctrl'] for e in events), 'public controls')
        source = runs[route]['child']['lifecycle']
        expected = ['78', source['suspend_key']['forwarded_hex'], source['cancel_key']['forwarded_hex'],'4e4558540a']
        require([data for _,data in trial['sent']] == expected, 'input')
        x, pause, escape, successor = [ns for ns,_ in trial['sent']]
        require(trial['before'][0] < trial['ready'][0] < x < trial['active'][0] < pause < trial['suspended'][0] <
                trial['resumed'][0] < escape < trial['exited'][0] < successor, 'order')
        mask = data['masks']['ICANON'] | data['masks']['ECHO']
        require(trial['before'][4] & mask == mask and not trial['active'][4] & mask, 'mode controls')
        result[route] = dict(suspended=trial['before'][1:] == trial['suspended'][1:],
                             resumed=trial['active'][1:] == trial['resumed'][1:],
                             restored=trial['before'][1:] == trial['exited'][1:],
                             next_line=trial['next'] == expected[-1], cursor_on_stderr=trial['stderr']=='1b5b3f323568')
    require(set(result)=={'direct','tmux'},'routes')
    return result


if __name__ == '__main__':
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
