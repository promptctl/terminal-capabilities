"""Q13.1. Separate live paint, lifecycle controls and the installed adapter's stream."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import HERE, ROOT, digest, receipt, require, same_json
from windows_read import observe, sample, surface

HOSTS = ('windows-terminal-native', 'windows-terminal-wsl', 'kitty-mac', 'kitty-ubuntu')
EARLY = '1db2b23c1e61a04112801d110ab85addcfa40617958b849d478b6e58021c1c10'


def load(key):
    return json.loads((ROOT/'evidence'/f'{key}.json').read_bytes())


# [LAW:parse-dont-validate] Equal empty mode records cannot establish restoration.
def session(child, native=False):
    require(child.get('restored') is True and 'failure' not in child, 'failed restoration')
    fields = {'input', 'output', 'error'} if native else {'iflag', 'oflag', 'cflag', 'lflag', 'vmin', 'vtime'}
    for stage in ('before', 'active', 'after'):
        modes = child[stage]
        require(set(modes) == fields and all(type(v) is int and v >= 0 for v in modes.values()), 'incomplete modes')
    require(child['before'] == child['after'] and child['before'] != child['active'],
            'failed restoration')
    require(same_json(child['tty'], [True]*3) and len(child['samples']) == 2, 'child')
    for visit in child['samples']:
        require(visit['probes']['unknown']['response'] == '', 'unobserved silence')
        attributes = bytes.fromhex(visit['probes']['attributes']['response'])
        require(attributes.startswith(b'\x1b[?') and attributes.endswith(b'c'), 'missing attributes')


def kitty(data, mac):
    child = data['child']
    session(child)
    expected = ('kitty-mac', 'Darwin', '26C60', '0.51.1') if mac else (
        'kitty-ubuntu', 'Linux', 'kitty\t0.32.2-1ubuntu0.4', '0.32.2')
    require((data['question'], data['method']) == ('Q13.1', 'M13.11b' if mac else 'M13.11') and
            (child['case'], child['system'], data['build'], data['kitty'].split()[1]) == expected and
            data['source'] == ('22d45a4b6cf76fb4e0ef2410881cf176fd00aeca40d85604c01c963ca1064c40' if mac else EARLY) and
            data['harness'] == digest(ROOT/'foundations/surface.py') and
            data['host'] == digest(HERE/'windows/host.py') and child['sha256'] == digest(HERE/'windows/child.py'),
            'wrong collector or build')
    require(data['commit'] == ('d455a7d31966458a0ea89a4b7343a31d3622fba1' if mac else
                               '8bf5ff3598332884024ba13ebe383060217b753c'), 'collector revision')
    require({'initial_window_width=80c', 'initial_window_height=24c', 'window_padding_width=0',
             'allow_remote_control=socket-only', 'shell_integration=disabled'}.issubset(data['profile']), 'profile')
    binaries = (('5624c8414b0972f89cf280c51b5dceedd4e026f7d5032b58683368f90e49dc1b',
                 '95fe880a10bb79a35598fd1bf85f00cc939d81f434f93ea1b25fe809e0620ca8') if mac else
                ('b7b45cea21aa33137a1952931d7dfbd4b05eb48647de519b46d17955db2ea2dd',)*2)
    require((data.get('executable'), data.get('remote')) == binaries, 'kitty binaries')
    require(data['closed'] is True and
            data['removed'] is True and data['stage'] == 'completed' and same_json(data['exit'], 0) and
            not data.get('forced') and 'failure' not in data, 'terminal exit')
    require(child['foreground'] is True and data['sent'] == child['key'] == '78'
            and type(data['elapsed_ns']) is int and data['elapsed_ns'] > 0, 'wrong session')
    if data['method'] == 'M13.11b':
        require(child['completed'] is True and same_json(child['pending'], 0), 'pending input')
    if not mac:
        require(child['wsl'] is False and 'Ubuntu 24.04' in data['system'] and
                data['run'] == '50052031046', 'Ubuntu pairing')
    blank = data['blank']
    surface(blank)
    require(type(blank['id']) is int and blank['id'] > 0, 'missing pane')
    require(blank['focused'] is True and blank['patches'] == [] and blank['size'] == data['first']['size']
            and blank['grid'] == data['first']['grid'], 'blank')
    views = []
    for i, key in enumerate(('first', 'second')):
        view = data[key]
        entry = child['samples'][i]
        require(same_json(view['id'], blank['id']) and view['grid'] == entry['grid'] and entry['foreground'] is True,
                'pane pairing')
        views.append(sample(entry, view))
    return views


def foreground(win, mac, ubuntu):
    require(win['method'] == 'M13.8b' and win['run'] == '50051774008' and
            win['digests'] == load('E48b')['digests'] and win['commit'] == '3bd15c816f2e90aaa876f27c9df20745bfb2902a',
            'Windows pairing')
    require(win['cleanup']['removed'] is True and win['cleanup']['unregistered'] is True, 'Windows cleanup')
    observations = {}
    images = dict(zip(HOSTS[2:], (mac, ubuntu)))
    builds = []
    for key in HOSTS[:2]:
        row, = [r for r in win['cases'] if r['case'] == key]
        item = observe(row, win)
        require('incomplete' not in item and item['resized'] and item['key_received'], 'Windows launch or cleanup')
        if key == HOSTS[0]:
            require(same_json(item['modes']['output'], 7), 'native mask')
        session(row['child'], key == HOSTS[0])
        images[key] = row['host']
        surface(row['host']['blank'])
        builds.append(row['host']['window']['version'])
        require(row['child']['sha256'] == win['digests']['child.py'] and row['host']['blank']['patches'] == []
                and row['host']['blank']['focused'] is True and row['host']['blank']['size'] == item['samples'][0]['window'],
                'Windows blank or child')
        observations[key] = item['samples']
    require(builds == ['1.25.2611.9001']*2, 'paired builds')
    observations[HOSTS[2]] = kitty(mac, True)
    observations[HOSTS[3]] = kitty(ubuntu, False)
    # [LAW:verifiable-goals] A complete, stable draw with missing or misplaced pixels challenges the prediction.
    results = {}
    for key, views in observations.items():
        require(views[0]['grid'] != views[1]['grid'] and views[0]['window'] != views[1]['window'], 'no resize')
        for phase, visit in enumerate(views):
            require(visit['controlled'] and visit['writer'] == visit['grid'] == visit['report'], 'unpaired output')
            image = images[key][('first', 'second')[phase]]
            results[f'{key}/{phase}'] = visit['pixels'] == visit['grid'] and margins(image)
        if results[f'{key}/0'] and results[f'{key}/1']:
            # The top-left patch stays at row 2, column 2. Scaling and window rounding can move it one pixel.
            a, b = (min(images[key][phase]['patches'], key=lambda box: (box[1], box[0]))
                    for phase in ('first', 'second'))
            results[f'{key}/1'] = all(abs(x-y) <= 1 for x, y in zip(a, b, strict=True))
    return results


def margins(image):
    # [LAW:verifiable-goals] The six-by-two markers leave at least one full cell on each side.
    width, height = image['size']
    return all(min(x, width-right) >= (right-x)/6 and min(y, height-bottom) >= (bottom-y)/2
               for x, y, right, bottom in image['patches'])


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
    treatments = ((key, phase, visit['writer'], arm) for key in HOSTS
                  for phase, visit in enumerate(children[key]['samples'])
                  for arm in ('measured', 'changed', 'withheld'))
    offset = 0
    for (key, phase, writer, arm), decision, grid in zip(treatments, data['decisions'], data['grids'], strict=True):
        label = f'{key}/{phase}/{arm}'
        facts, vt, colour = prediction(key, arm)
        require(decision['name'] == label and same_json(decision['facts'], facts) and
                type(decision['ns']) is int and decision['ns'] > 0, 'wrong treatment')
        require(type(decision['length']) is int and 0 < decision['length'] <= len(stream)-offset, 'partial frame')
        end = offset+decision['length']
        expected = bytes.fromhex(writer['bytes']) if arm == 'measured' else b'READY'
        # [LAW:verifiable-goals] A complete wrong alternative is contrary evidence. A split frame is invalid.
        require(stream[offset:end] in (b'READY', bytes.fromhex(writer['bytes'])),
                'partial frame')
        observed = decision['decision']
        require(set(observed) == set(vt) and ('mode' not in vt or observed['mode'] == facts['mode']),
                'partial decision')
        require(isinstance(grid, dict) and same_json([grid.get('cols'), grid.get('rows')], writer['grid']) and
                all(isinstance(grid.get(field), list) for field in ('lines', 'cursor', 'spans')) and
                len(grid['cursor']) == 2, 'missing or stale observer grid')
        results[label] = (same_json(observed, vt) and same_json(decision.get('colour'), colour if pilot else None)
                          and stream[offset:end] == expected and
                          same_json(grid, marker(writer['grid'], arm == 'measured')))
        offset = end
    require(offset == len(stream), 'unattributed bytes')
    return results


if __name__ == '__main__':
    require(all(replay(load('E99'), True).values()), 'initial replay')
    outcomes = replay(load('E99b'))
    require(all(outcomes.values()), str([name for name, ok in outcomes.items() if not ok]))
    print('Eight foreground paints and 24 installed treatments matched')
