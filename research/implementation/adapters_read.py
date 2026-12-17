"""M13.10. Compare paired frames, handler delivery and measured writer facts offline."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import HERE, ROOT, digest, receipt, require, same_json

PILOT = ('ecdd5185664f3e43a19b30e375619adfa5f32f814bb62876166577d9f7b54635',
         '2d4ab666a84db99672daf986d6718edb58e8487235cc3bc02a39c2788006ccbe')
URL = 'https://example.org/study'
TEXT = '[there] ' + URL
ROWS = [('pty', 'terminal'), ('pipe', 'redirected'), ('relay', 'widget'), ('strip', 'widget'),
        ('record', 'replay'), ('terminal', 'terminal'), ('redirect', 'redirected'), ('withheld', 'unmeasured')]


def read(data, heading='Package checks', pilot=False):
    method = 'M13.10' if pilot else 'M13.10b'
    receipt(data, ('Q13.1', method), 'D4.2.md', 'adapters', '0.25.0', heading, PILOT if pilot else None)
    path = ROOT/'foundations/wsl/E25.json'
    guest = json.loads(path.read_bytes())
    require(digest(path) == data['wsl'] and guest['cleanup']['isolated_distro_unregistered'], 'WSL record')
    wsl = {'terminal': guest['frontend_attempts']['windows_terminal'], 'redirect': guest['process_stream_control']}
    require(len(data['rows']) == len(ROWS), 'writer count')
    answers = {}
    for row, (name, rule) in zip(data['rows'], ROWS):
        tty = name == 'pty'
        actual = dict(transport='pty' if tty else 'pipe', isTTY=tty)
        descriptor = actual if name not in (*wsl, 'withheld') else dict(transport='wsl')
        if name in wsl:
            descriptor['isTTY'] = wsl[name]['probe']['fds']['1']['isatty']
            require(descriptor['isTTY'] is (name == 'terminal'), 'WSL descriptor')
        env = dict(TERM='xterm-256color')
        if name == 'record':
            env['FORCE_COLOR'] = '2'
        destination = 'replay' if name == 'record' else None
        if rule == 'widget':
            destination = dict(kind='widget', handle='panel', handlers=dict(hyperlink='viewer'),
                               widget=dict(columns=80, rows=21), backend=dict(columns=64, rows=16))
        require(row['name'] == name and row['tty'] is tty and row['closed'] is True and row['exit'] == 0 and
                not row['error'] and row['ns'] > 0 and row['env'] == env and same_json(row['actual'], actual) and
                same_json(row['descriptor'], descriptor) and same_json(row.get('destination'), destination), 'writer')
        if not pilot:
            require(row['links'] == ('always' if name in ('pipe', 'relay', 'strip') else 'auto'), 'link intent')
        ink = name in ('pty', 'terminal', 'record', 'relay')
        linked = name == 'relay'
        raw = bytes.fromhex(row['frame'])
        require(raw.startswith(b'[') and raw.endswith(('] ' + URL).encode()) and
                (b'\x1b[' not in raw or b'\x1b[0m' in raw), 'brackets or reset')
        label = '\x1b[38;5;67mthere\x1b[0m' if ink else 'there'
        if linked:
            label = '\x1b]8;;' + URL + '\x1b\\' + label + '\x1b]8;;\x1b\\'
        vt = row['vt']
        status = {'redirected': 'disabled', 'replay': 'replay', 'unmeasured': 'unknown'}.get(rule, 'enabled')
        expected = dict(platform='posix', transport=descriptor['transport'], rule='vt.'+rule, status=status,
                        action='literal' if status in ('disabled', 'unknown') else 'controls')
        cause = 'formatter.strip' if name == 'strip' else 'vt.'+rule
        colour = dict(kind='use', encoding='indexed', forced=name == 'record') if ink else dict(
            kind='fallback', text='plain', cause=cause)
        fallback = {'terminal': 'links.unknown', 'replay': 'sink.redirected'}.get(rule, cause)
        link = dict(kind='use', encoding='osc8', route=[dict(kind='native', at=0)], forced=True,
                    text='include-url') if linked else dict(kind='fallback', text='plain-url', cause=fallback)
        answers[name] = (raw == TEXT.replace('there', label).encode() and same_json(vt, expected) and
                         same_json(row['colour'], colour) and same_json(row['link'], link) and
                         row.get('registration') == ('registered' if rule == 'widget' else None))
    observer = data['browser']
    widget = ('76253a12a125a76e24da512679bf89855649b130002e9ffbb1017211e3112cfa'
              if pilot else digest(HERE/'widget.mjs'))
    require(observer['harness_sha256'] == digest(ROOT/'foundations/chrome.mjs') and
            observer['lock_sha256'] == digest(ROOT/'foundations/package-lock.json') and
            observer['recorder_sha256'] == widget and observer['method'] == method and
            observer['question'] == 'Q13.1' and observer['engine'] == '6.0.0' and
            observer['node'] == data['node'] and observer['chrome'].startswith('159.') and
            observer['disconnected'] is True and observer['errors'] == [] and len(observer['cases']) == 3, 'browser')
    for case, row in zip(observer['cases'], data['rows'][1:4]):
        cells, clicks = case['cells'], case['clicks']
        linked = row['name'] == 'relay'
        require(case['frame'] == row['frame'] and case['disposed'] is True and cells['grid'] == [80, 21] and
                cells['w'] > 0 and cells['h'] > 0 and cells['text'].startswith('[') and ']' in cells['text'] and
                len(clicks) == 3 and clicks[0] == clicks[2] == [] and
                isinstance(clicks[1], list) and (not linked or clicks[1]), 'click control')
        target = [dict(provider='viewer', uri=URL)] if linked else []
        answers['cells.'+row['name']] = (cells['text'] == TEXT and clicks[1] == target and
                                         cells['colours'] == [None]+[67 if linked else None]*5+[None])
    return answers


def replay():
    for key, heading in [('E94', 'Initial checks'), ('E94b', 'Initial checks'), ('E94c', 'Package checks')]:
        yield key, read(json.loads((ROOT/'evidence'/f'{key}.json').read_bytes()), heading, key == 'E94')


if __name__ == '__main__':
    for key, answers in replay():
        require(all(answers.values()), str(answers))
        print(key, 'matched eight writers and three widget frames')
