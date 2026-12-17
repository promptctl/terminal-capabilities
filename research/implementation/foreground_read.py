"""Q13.1. Separate live paint, lifecycle controls and the installed adapter's stream."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import HERE, ROOT, digest, receipt, require, same_json
from windows_read import read as windows, sample

HOSTS = ('windows-terminal-native', 'windows-terminal-wsl', 'kitty-mac', 'kitty-ubuntu')
EARLY = '1db2b23c1e61a04112801d110ab85addcfa40617958b849d478b6e58021c1c10'


def load(key):
    return json.loads((ROOT/'evidence'/f'{key}.json').read_bytes())


def kitty(data, mac):
    child = data['child']
    expected = ('kitty-mac', 'Darwin', '26C60', '0.51.1') if mac else (
        'kitty-ubuntu', 'Linux', 'kitty\t0.32.2-1ubuntu0.4', '0.32.2')
    require((data['question'], data['method']) == ('Q13.1', 'M13.11b' if mac else 'M13.11') and
            (child['case'], child['system'], data['build'], data['kitty'].split()[1]) == expected and
            data['source'] == ('22d45a4b6cf76fb4e0ef2410881cf176fd00aeca40d85604c01c963ca1064c40' if mac else EARLY) and
            data['harness'] == digest(ROOT/'foundations/surface.py') and
            data['host'] == digest(HERE/'windows/host.py') and child['sha256'] == digest(HERE/'windows/child.py'),
            'wrong collector or build')
    require('allow_remote_control=socket-only' in data['profile'] and data['closed'] is True and
            data['removed'] is True and data['stage'] == 'completed' and same_json(data['exit'], 0) and
            not data.get('forced') and 'failure' not in data and 'failure' not in child and
            child['restored'] is True and child['before'] == child['after'] and child['before'] != child['active'],
            'failed restoration')
    require(child['foreground'] is True and same_json(child['tty'], [True]*3) and data['sent'] == child['key'] == '78'
            and len(child['samples']) == 2 and data['elapsed_ns'] > 0, 'wrong session')
    if mac:
        require(child['completed'] is True and same_json(child['pending'], 0), 'pending input')
    else:
        require(child['wsl'] is False and 'Ubuntu 24.04' in data['system'] and
                data['run'] == '50052031046', 'Ubuntu pairing')
    blank = data['blank']
    require(blank['focused'] is True and blank['patches'] == [] and blank['size'] == data['first']['size']
            and blank['grid'] == data['first']['grid'], 'blank')
    views = []
    for i, key in enumerate(('first', 'second')):
        view = data[key]
        entry = child['samples'][i]
        require(view['id'] == blank['id'] and view['grid'] == entry['grid'] and entry['foreground'] is True,
                'pane pairing')
        views.append(sample(entry, view))
    return views


def foreground(win, mac, ubuntu):
    require(win['method'] == 'M13.8b' and win['run'] == '50051774008' and
            win['digests'] == load('E48b')['digests'] and win['commit'] == '3bd15c816f2e90aaa876f27c9df20745bfb2902a',
            'Windows pairing')
    measured = windows(win)
    observations = {}
    builds = []
    for key in HOSTS[:2]:
        item = measured[key]
        require('incomplete' not in item and item['resized'] and item['key_received'], 'Windows launch or cleanup')
        row, = [r for r in win['cases'] if r['case'] == key]
        builds.append(row['host']['window']['version'])
        require(row['child']['sha256'] == win['digests']['child.py'] and row['host']['blank']['patches'] == []
                and row['host']['blank']['focused'] is True and row['host']['blank']['size'] == item['samples'][0]['window'],
                'Windows blank or child')
        observations[key] = item['samples']
    require(builds == ['1.25.2611.9001']*2 and same_json(measured[HOSTS[0]]['modes']['output'], 7), 'paired builds and mask')
    observations[HOSTS[2]] = kitty(mac, True)
    observations[HOSTS[3]] = kitty(ubuntu, False)
    # [LAW:verifiable-goals] A complete, stable draw with missing or misplaced pixels challenges the prediction.
    results = {}
    for key, views in observations.items():
        require(views[0]['grid'] != views[1]['grid'] and views[0]['window'] != views[1]['window'], 'no resize')
        for phase, visit in enumerate(views):
            require(visit['controlled'] and visit['writer'] == visit['grid'] == visit['report'], 'unpaired output')
            results[f'{key}/{phase}'] = visit['pixels'] == visit['grid']
    return results


def prediction(key, arm):
    measured, withheld = arm == 'measured', arm == 'withheld'
    native = key == 'windows-terminal-native'
    facts = dict(platform='windows' if native else 'posix')
    if key == 'windows-terminal-wsl':
        facts['transport'] = 'wsl'
    vt = dict(facts)
    if not withheld:
        if native:
            facts['mode'] = dict(status='read', flags=7 if measured else 3)
            vt.update(mode=facts['mode'], processedOutput=True, vt=measured)
        else:
            facts['isTTY'] = measured
    rule = ('console' if native else 'terminal') if measured else (
        'unmeasured' if withheld else 'disabled' if native else 'redirected')
    vt.update(status='enabled' if measured else 'unknown' if withheld else 'disabled',
              action='controls' if measured else 'literal', rule='vt.'+rule)
    colour = dict(kind='use', encoding='indexed', forced=False) if measured else dict(
        kind='fallback', text='plain', cause='vt.'+rule)
    return facts, vt, colour


def marker(grid, measured):
    cols, rows = grid
    if not measured:
        return dict(cols=cols, rows=rows, cursor=[5, 0], lines=[[0, 'READY']], spans=[])
    spans, lines = [], []
    for y in (1, 2, rows-3, rows-2):
        spans.append([y, 1, 7, 0x00ff00])
        if y <= 2:
            spans.append([y, cols-7, cols-1, 0x00ff00])
        lines.append([y, ' '*spans[-1][2]])
    return dict(cols=cols, rows=rows, cursor=[0, 0], lines=lines, spans=spans)


def replay(data, pilot=False):
    tools = (('e173a1e14547bad1954dff996c899795f90e53aa6a635502fdfcc357105f232a',
              'e60dfb70c31b61fb3dcf9107c53b7c1ae6f0fb127462d8c156fe1ba3d5be8fca') if pilot else
             (digest(HERE/'foreground_replay.py'), digest(HERE/'foreground.mjs')))
    receipt(data, ('Q13.1', 'M13.11' if pilot else 'M13.11c'), 'D4.4.md', 'foreground', '0.26.1', tools=tools)
    require(data['observer'] == digest(ROOT/'display/marker.mjs') and data['engine'] == '6.0.0' and
            data['env'] == dict(TERM='xterm-256color') and same_json(data['observer_exit'], 0), 'observer')
    keys = ('E96', 'E97b', 'E98')
    require(data['sources'] == {k: digest(ROOT/'evidence'/f'{k}.json') for k in keys}, 'source pairing')
    win, mac, ubuntu = map(load, keys)
    results = foreground(win, mac, ubuntu)
    children = {row['case']: row['child'] for row in win['cases'] if row['app'] == 'windows-terminal'}
    children.update({d['child']['case']: d['child'] for d in [mac, ubuntu]})
    stream = bytes.fromhex(data['received'])
    require(len(data['decisions']) == len(data['grids']) == 24, 'partial trial')
    i = offset = 0
    for key in HOSTS:
        for phase, visit in enumerate(children[key]['samples']):
            for arm in ('measured', 'changed', 'withheld'):
                label = f'{key}/{phase}/{arm}'
                decision = data['decisions'][i]
                facts, vt, colour = prediction(key, arm)
                require(decision['name'] == label and same_json(decision['facts'], facts) and
                        decision['ns'] > 0 and decision['length'] > 0, 'wrong treatment')
                end = offset+decision['length']
                writer = visit['writer']
                expected = bytes.fromhex(writer['bytes']) if arm == 'measured' else b'READY'
                results[label] = (same_json(decision['decision'], vt) and same_json(decision.get('colour'), colour if pilot else None)
                                  and stream[offset:end] == expected and
                                  same_json(data['grids'][i], marker(writer['grid'], arm == 'measured')))
                offset = end
                i += 1
    require(offset == len(stream), 'unattributed bytes')
    return results


if __name__ == '__main__':
    require(all(replay(load('E99'), True).values()), 'initial replay')
    outcomes = replay(load('E99b'))
    require(all(outcomes.values()), str([name for name, ok in outcomes.items() if not ok]))
    print('Eight foreground paints and 24 installed treatments matched')
