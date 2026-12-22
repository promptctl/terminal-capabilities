"""Offline controls shared by the diagnostic span comparisons."""
from base64 import b64decode
import json
from pathlib import Path
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import ROOT, HERE, digest, require, same_json

HOSTS = ('direct', 'tmux', 'styled', 'screen')
BINARY = '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0'
FEATURES = 'bpaste,ccolour,clipboard,hyperlinks,cstyle,focus,title'
TERM = 'xterm-256color'


def load(name):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


def observations(data, hosts, text, *, original=False, chrome='159.0.8154.108'):
    files = ('implementation/stripe.py', 'display/capture.py', 'display/stripe.mjs', 'display/package-lock.json')
    tools = {p: digest(ROOT/p) for p in files}
    if original:
        tools['implementation/stripe.py'] = '734160c21f1bdb832dae91f9e0b3077fe1f00c6dd3a30518936fe49d5131265f'
    require(data['instruments'] == tools, 'instruments')
    require(data['tmux'] == 'tmux 3.8a' and data['screen'] == 'Screen version 4.00.03 (FAU) 23-Oct-06' and
            data['description'] == '1337bed9e9bb93e5f5fe4a0a2b418db3562d986f211a79279692a65feb3cbf88' and
            data['binaries'] == dict(tmux=BINARY, screen='62f72353da838904561822411b16470aaceb48e8b097bc98d07b534705e4e5a5'),
            'build')
    browser = data['observer']
    require(browser['engine'] == '6.0.0' and browser['chrome'] == chrome and
            browser['node'] == 'v26.15.0' and browser['playwright'] == '1.66.0' and browser['closed'] is True and
            browser['pages'] == ['about:blank'] and browser['errors'] == [] and same_json(data['observer_exit'], 0)
            and 'failure' not in data and data['elapsed_ns'] > 0, 'observer')
    for host, row, view in zip(hosts, data['rows'], browser['visits'], strict=True):
        writer = row['writer']
        active = None
        if host in ('tmux', 'styled'):
            flags = FEATURES.replace(',hyperlinks', '') if data['method'] == 'M03.3b' else FEATURES
            active = TERM+'|1|1|'+flags+(',usstyle' if host == 'styled' else '')
        pane = 'tmux-256color' if active else 'screen.'+TERM if host == 'screen' else TERM
        require(row['host'] == host and writer['before'] == writer['after'] == active and row['pane_term'] == pane,
                'changed path')
        require(row['acknowledged'] is True and row['removed'] is True and same_json(row['client_exit'], 0) and
                0 < row['frame_ms'] <= 6000 and writer['grid'] == writer['final'] == [80, 24] and
                writer['elapsed_ns'] > 0 and writer['sent'] == len(bytes.fromhex(row['emitted'])), 'writer')
        require(view['frame'] == row['frame_hex'] and bytes.fromhex(view['frame']).endswith(b']END') and
                (host != 'direct' or view['frame'] == row['emitted']), 'frame pairing')
        label = text(row) if callable(text) else text
        require(view['text'] == label and view['wipe'] == '' and view['ms'] > 0 and len(view['cells']) == len(label)
                and all(len(c) == 6 and type(c[0]) is int and type(c[1]) is bool for c in view['cells']), 'grid')
        pixels = zlib.decompress(b64decode(view['pixels'], validate=True))
        require((view['x'], view['y'], view['dx'], view['dy']) == (8, 8, 13.2, 25)
                and len(pixels) == int(len(label)*view['dx'])*25*4 and len(set(pixels[::4])) > 1, 'crop')
        yield row, view['cells'], pixels


def installed(data, study, version, caller, recorder, method, question='Q03.1', heading='Package checks', original_caller=None):
    require((data['question'], data['method'], data['package']) == (question, method, version) and
            data['node'] == data['observer']['node'] and same_json(data['exit'], 0) and
            data['source'] == digest(ROOT/'evidence/E100.json') and data['adapter'] == digest(HERE/'stripes.py') and
            data['caller'] == (original_caller or digest(HERE/caller)) and data['recorder'] == digest(HERE/recorder), 'installed caller')
    section, = [s for s in (HERE/study).read_text().split('\n## ') if s.startswith(heading+'\n')]
    require(len(data['sha256']) == 64 and any(line.startswith('Node '+data['node']+' passed ') and
            'The '+version+' archive SHA-256 was '+chr(96)+data['sha256']+chr(96) in line
            for line in section.splitlines()), 'package')
    for host, case in zip(HOSTS, data['inputs'], strict=True):
        hops, term = [], TERM
        if host == 'screen':
            term = 'screen.'+TERM
            hops = [dict(kind='screen', profile='E04', version='4.00.03')]
        if host in ('tmux', 'styled'):
            term = 'tmux-256color'
            hops = [dict(kind='tmux', client=dict(term=TERM, visible=True, binary=BINARY, version='tmux 3.8a',
                features=FEATURES+(',usstyle' if host == 'styled' else ''), request='hyperlinks', allowPassthrough='off'))]
        expected = dict(output=dict(kind='tty'), env=dict(TERM=term), path=dict(hops=hops, end='display'),
                        build=dict(product='xterm.js', version='6.0.0'))
        require(same_json(case, dict(host=host, target=expected)), 'input pairing')
