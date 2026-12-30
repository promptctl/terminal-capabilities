"""Replay the endpoint observations independently of the routing implementation."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import inputs, load, require, same_json, report
from link_records import ROOT, digest
from layers import FILES
from tmux_grid_read import read as grid_read, SERVER
from foundations.transport.read import load as transport, URI

ESC, ST = b'\x1b', b'\x1b\\'
QUERY = b'\x1b[7;13H\x1b[6n'
NATIVE = b'\x1b[3;7R'.hex()
OUTER = b'\x1b[7;13R'.hex()
LINKS = [None] + [URI]*5 + [None]
PATHS = [(['tmux'], 'off'), (['tmux'], 'on'), (['screen'], None),
         (['tmux', 'screen'], 'on'), (['screen', 'tmux'], 'on')]


def stimulus(path, name):
    end = b'\x07' if name == 'bel' else ST
    opener = b'\x1b]8;;'
    body = (b'\x1b[1;1H[' + opener + URI.encode() + end + b'there' + opener + end + b']END')
    if name == 'native':
        return body + b'\x1b[3;7H\x1b[6n', []
    if name == 'forward':
        body = QUERY
    sizes = []
    for hop in reversed(path):
        if hop == 'tmux':
            body = b'tmux;' + b'\x1b\x1b'.join(body.split(ESC))
        body = b'\x1bP' + body + ST
        sizes.insert(0, len(body))
    return body, sizes


def setup(trial):
    require(trial['method'] == 'M05.3b' and trial['question'] == 'Q05.3' and 'failure' not in trial and
            trial['tmux'] == 'tmux 3.8a' and trial['screen'].startswith('Screen version 4.00.03 ') and
            trial['engine'] == '6.0.0' and trial['binaries'] == dict(tmux=SERVER,
                screen='62f72353da838904561822411b16470aaceb48e8b097bc98d07b534705e4e5a5'), 'builds')
    tools = ['implementation/layer_wire.py', 'clients.py', 'foundations/transport/grid.mjs',
             'display/package-lock.json', 'implementation/audience.py', 'implementation/handoff.py']
    require(trial['tools'] == {p:digest(ROOT/p) for p in tools}, 'observer')
    arms = [(p,g,n) for p,g in PATHS for n in ['native','bel','st','forward']]
    for row, (path, gate, name) in zip(trial['cases'], arms, strict=True):
        before = row['before']
        require(row['path'] == path and row['sample']['name'] == name and before == row['after'], 'order')
        if gate:
            term, features = before['client'].split('|')
            require(before['active'] == '1|1' and before['gate'] == gate and 'hyperlinks' in features.split(',') and
                    term == ('screen.xterm-256color' if path == ['tmux','screen'] else 'xterm-256color'), 'client')
        else:
            require(before is None, 'unexpected client')
        teardown = row['teardown']
        require(row['restored']['restored'] and row['tmux_closed'] and row['screen_closed'] and
                same_json(row['parser_exit'], 0) and same_json(teardown['exit'], 0) and teardown['restored'] and
                teardown['changed'] in ([], [3]) and teardown['lflag_delta'] in (0, 536870912), 'teardown')
        shot = row['sample']
        require(shot['control']['sent'] == b'\x1b[2J\x1b[10;1HCONTROL'.hex() and
                b'CONTROL' in bytes.fromhex(shot['barrier']['hex']) and not shot['reset']['replies'] and
                shot['reset']['grid'] == dict(size=[80,24], labels=[], cursor=[7,9]) and
                shot['seen']['grid']['size'] == [80,24] and row['elapsed_ns'] > 0 and
                all(shot[k]['elapsed_ns'] > 0 for k in ('barrier','outer','early','later')), 'barrier')
        sent, sizes = stimulus(path, name)
        require(shot['sent']['sent'] == sent.hex(), 'frame')
        yield path, shot, sizes


def wire(trial, decisions):
    checks = {}
    for i, ((path, shot, sizes), answer) in enumerate(zip(setup(trial), decisions, strict=True)):
        name = shot['name']
        seen = shot['seen']
        labels = seen['grid']['labels']
        raw = bytes.fromhex(shot['outer']['hex'])
        early, later = shot['early']['hex'], shot['later']['hex']
        delivered = answer['opaque'] == 'open'
        if name != 'native':
            checks[f'{i}.size'] = same_json(sizes, answer['sizes'])
            if trial['cases'][i]['before'] and trial['cases'][i]['before']['gate'] == 'off':
                obstacle = 'gate.off'
            elif path == ['screen', 'tmux'] or 'screen' in path and name == 'st':
                obstacle = 'nested-terminator'
            else:
                obstacle = 'open'
            checks[f'{i}.reason'] = answer['opaque'] == obstacle
        if name == 'forward':
            reached = raw.count(QUERY) == 1
            checks[f'{i}.origin'] = (not early and seen['replies'] == ([OUTER] if reached else []) and
                later == (OUTER if reached else '') and delivered == reached and
                answer['action'] == ('wrapped' if reached else 'decline') and
                same_json(answer['responder'], 0 if len(path) == 1 else 'unknown'))
            continue
        if name == 'native':
            require(len(labels) == 1 and b'there' in raw, 'native label')
            checks[f'{i}.local'] = early == NATIVE and not later and not seen['replies'] and b'\x1b[6n' not in raw
            delivered = answer['outcome'] == 'delivered'
        else:
            require(not early and not later and not seen['replies'], 'unexpected input')
        linked = labels == [dict(row=0, col=0, links=LINKS)]
        clean = not labels or labels == [dict(row=0, col=0, links=[None]*7)]
        # A truncated OSC can still contain the URI. Require closed markup and both neighbours.
        intact = any(re.search(rb'\[\x1b\]8;[^;\x1b\x07]*;' +
            re.escape(URI.encode() + end + b'there\x1b]8;;' + end + b']END'), raw) for end in [b'\x07', ST])
        action = 'native' if 'screen' not in path else 'wrapped' if linked else 'text'
        checks[f'{i}.target'] = (linked and intact or clean and not intact) and linked == delivered and answer['action'] == action
    return checks


def read(record):
    trial, grid, versions, audience, *_ = inputs(record, 'Q05.3','M05.4b','layers', FILES,
                                               '0.50.0','D9.1.md', dispatcher=False)
    cases = record['cases']
    checks = wire(trial, cases['wire'])
    observations = transport([ROOT/p for p in FILES[4:7]], ROOT/FILES[7])
    require(set(observations) == set(cases['transport']), 'all transports')
    for path, frames in observations.items():
        link, query = (cases['transport'][path][k] for k in ('link', 'query'))
        nested = path in ('tmux-screen','screen-tmux')
        if path in ('direct', 'ssh-pipe', 'ssh-pty', 'zellij'):
            checks[path+'.actions'] = (link['action'] == 'native' and
                query['action'] == ('decline' if path == 'zellij' else 'native'))
        checks[path+'.link'] = all((link['outcome'] == 'delivered') == (f['link'] == 'scoped') and
            f['link'] != 'other' and not f['neighbours'] and f['label'] == ([URI] if f['link'] == 'scoped' else [])
            for f in frames)
        checks[path+'.query'] = all(f['response'] == NATIVE and same_json(query['responder'],
            'display' if f['grid_response'] else 'unknown' if nested else 0) for f in frames)
    for i, (result, choice) in enumerate(zip(grid_read(grid), cases['features'], strict=True)):
        preferred = 'native' if result['native'] == 'linked' else 'wrapped' if result['wrapped'] == 'linked' else 'text'
        checks[f'features.{i}'] = result['exact_bytes'] and choice['action'] == preferred
    pane, = [c['child'] for c in versions['cases'] if c['case'] == 'tmux']
    reply, = [p for p in pane['probes'] if p['name'] == 'xtversion']
    require(pane['restored'] and bytes.fromhex(reply['reply_hex']) == b'\x1bP>|tmux 3.8a\x1b\\', 'version')
    contrast = cases['contrast']
    checks['identity'] = [a['endpoint'] for a in contrast[:4]] == ['unsupported','supported','unknown','unknown']
    checks['fallback'] = [a['action'] for a in contrast] == [
        'text','native','text','text','text','text','decline','text','native','decline']
    checks['gap'] = same_json([a['responder'] for a in cases['origin']], [0,'unknown'])
    wrapped, _ = stimulus(['tmux'], 'forward')
    sent, = [e['sent'] for e in audience['events'] if e.get('label') == 'FORWARD' and 'sent' in e]
    require(bytes.fromhex(sent).startswith(wrapped) and len(wrapped) == 22, 'E14 prefix')
    checks['limits'] = [(a['sizes'], a['action'], a['opaque']) for a in cases['boundaries']] == [
        ([22], 'wrapped', 'open'), ([22], 'decline', 'size-limit')]
    return checks


if __name__ == '__main__':
    report(read(load('E159b')))
