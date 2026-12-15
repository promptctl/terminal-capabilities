"""Read host observations without the library, GUI or active terminal."""
import base64
import zlib
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1] / 'foundations'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check(run, tool):
    require(run['disconnected'] and not run['errors'], 'browser cleanup')
    for name, key in [(tool + '.mjs', 'recorder'), ('chrome.mjs', 'harness'), ('package-lock.json', 'lock')]:
        require(sha256((ROOT/name).read_bytes()).hexdigest() == run[key + '_sha256'], 'observer source')


def progress(run):
    check(run, 'progress/lifecycle')
    result = {}
    sent = ['', '1;30', '1;30', '4;30', '2;30', '3;0', '1;100', '0;0', '1;12', '0;0', '0;0']
    for policy in ['bar', 'alert', 'both', 'none', 'filtered']:
        trial = run['paths'][policy]
        rows = trial['rows']
        require(trial['disposed'] and len(rows) == len(sent), 'progress teardown')
        for i, (item, data) in enumerate(zip(rows, sent)):
            request = '\x1b]9;4;' + data + '\x07' if data else ''
            require(item['raw'] == request and item['delivered'] == ('' if policy == 'filtered' else request) + 'X'
                    and item['ms'] > 0 and item['marker'] == 'X'*(i+1), 'delivery')
        values = [item['value'] for item in rows]
        counts = [len(item['alerts']) for item in rows]
        require(values[0] is None and counts[0] == 0, 'ordinary text')
        result[policy] = dict(values=values, alerts=counts)
    require(result['bar']['values'][1] == 30 and result['alert']['alerts'][1] == 1, 'positive controls')
    return result


def attention(run):
    check(run, 'progress/attention')
    results = {}
    for trial in run['trials']:
        name, steps = trial['route'], trial['log']
        require(trial['cleanup'] and len(steps) == 8, 'teardown')
        clients = 2 if name == 'broadcast' else 1
        require([s['stage'] for s in steps] == ['ordinary','attention','basic','other','open','update','activate','close'],
                'protocol order')
        require([s['bytes'] for s in steps] == ['', '\x07', '\x1b]9;ONE\x07', '\x1b]777;notify;TEST;TWO\x07',
                '\x1b]99;i=sample:a=report;THREE\x1b\\', '\x1b]99;i=sample:a=report;FOUR\x1b\\', '',
                '\x1b]99;i=sample:p=close;\x1b\\'], 'stimulus')
        for i, step in enumerate(steps):
            require(step['ms'] > 0 and len(step['states']) == clients and
                    all(s['marker'] == 'X'*(i+1) for s in step['states']), 'clients')
        outcomes = results[name] = []
        for index in range(clients):
            before, bell, basic, other, new, updated, clicked, after = [s['states'][index] for s in steps]
            require(before['bells'] == '0' and not before['notices'] and not updated['generated']
                    and not updated['delivered'], 'baseline')
            require(clicked['generated'] == (['\x1b]99;i=sample;\x1b\\'] if index == 0 else []), 'callback count')
            outcomes.append(dict(bell=bell['bells'] == '1' and not bell['notices'],
                simple=basic['notices'] == ['ONE'] and other['notices'] == ['ONE', 'TWO'],
                updated=new['notices'] == ['ONE', 'TWO', 'THREE'] and updated['notices'] == ['ONE','TWO','FOUR'],
                returned=clicked['delivered'] == ['\x1b]99;i=sample;\x1b\\'],
                dismissed=after['notices'] == ['ONE', 'TWO']))
    require(set(results) == {'complete','no-return','no-close','broadcast'}, 'route matrix')
    return results


def titles(run):
    check(run, 'decorate')
    results = []
    require([row['pop'] for row in run['cases']] == [True, False], 'title matrix')
    fields = ['window', 'tab', 'colour', 'badge', 'status']

    def visible(step):
        return [step[k] for k in fields]

    for trial in run['cases']:
        rows = trial['rows']
        require(trial['disposed'] and trial['interrupted'] and
                all(r['ms'] > 0 and r['text'] == 'X'*(i+1) for i,r in enumerate(rows)), 'title controls')
        before, push, set_title, shell, pop, reset, restore = rows
        require(visible(before) == ['custom', 'custom', 'rgb(40, 0, 0)', 'A', 'ready'], 'baseline')
        require(push['bytes'] == '\x1b[22;2t' and pop['bytes'] == '\x1b[23;2t'
                and reset['bytes'] == '\x1b]2;\x07' and restore['bytes'] == before['bytes'], 'title controls')
        results.append(dict(preview=visible(set_title), shell=visible(shell), pop=visible(pop),
                            reset=visible(reset), restored=visible(before) == visible(restore)))
    return results


def pane(run):
    require(run['recorder_sha256'] == sha256((ROOT.parent/'implementation/pane_title.py').read_bytes()).hexdigest(),
            'pane source')
    require(run['gone'] and run['removed'] and len(run['rows']) == 4, 'session teardown')
    results = []
    for i, row in enumerate(run['rows']):
        require(row['ns'] > 0 and f'MARK{i}' in row['body'], 'title marker')
        title, window, width = row['surface'].split('|')
        require(width == '80', 'pane width')
        results.append((title, window))
    return results


def cursors(run):
    check(run, 'cursors')
    result = []
    require([r['adapter'] for r in run['cases']] == [False, True], 'pointer matrix')
    for trial in run['cases']:
        require(trial['disposed'], 'cursor teardown')
        states = {}
        for row in trial['rows']:
            require(row['marker'] == '    X' and row['ms'] > 0 and
                    row['focused'] == (row['stage'] != 'blur'), 'focus')
            w, h = row['width'], row['height']
            data = zlib.decompress(base64.b64decode(row['pixels']))
            require(w % 3 == 0 and w > 0 and h > 0 and len(data) == w*h*4, 'calibration')
            ink = set()
            for i in range(0, len(data), 4):
                r, g, b, a = data[i:i+4]
                require(a == 255, 'opaque background')
                if r or g or b:
                    x, y = i//4 % w, i//4 // w
                    require(x < w//3, 'negative space')
                    ink.add((x, y, r, g, b))
            states[row['stage']] = (ink, row['style'])
        parent, pointer = states['parent']
        require(len(parent) == w*h//3 and pointer == ('crosshair' if trial['adapter'] else 'text'), 'parent')
        result.append(dict(counts={k:len(v[0]) for k,v in states.items()},
                           styles={k:v[1] for k,v in states.items()},
                           changed=states['shape'][0] != states['colour'][0],
                           refocused=states['nested'] == states['focus'],
                           reset_custom=parent == states['reset'][0],
                           restored=states['restore'] == states['parent']))
    return result


if __name__ == "__main__":
    for path in sys.argv[1:]:
        sample = json.loads(Path(path).read_bytes())
        print({'M12.2': progress, 'M12.3': attention, 'M14.4': pane if 'tmux' in sample else titles,
               'M14.5': cursors}[sample['method']](sample))
