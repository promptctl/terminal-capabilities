"""M03.3. Compare actual cells and same-position crops, independent of the detector."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe_read import HOSTS, installed, load, observations, require

LABEL = 'P[WW][WW][WW]END'
NAMES = ('plain', 'single', 'requested')
CODES = ('', '4', '4:2', '4:3')
SINGLE = (1, 1, 1)
RICH = (1, 2, 3)


def stimulus(styles):
    return ('P'+''.join('[\x1b['+CODES[s]+'mWW\x1b[24m]' if s else '[WW]' for s in styles)+'END').encode().hex()


def grid(styles, inverse=False):
    return [(styles[i//4] if char == 'W' else 0, inverse and i >= 10) for i, char in enumerate(LABEL)]


def read(raw, trial, *, initial=False):
    require((raw['question'], raw['method']) == ('Q03.1', 'M03.3'), 'registration')
    installed(trial, 'D5.1.md', '0.27.0', 'shapes.mjs', 'stripes.py', 'M03.3',
              heading='First checks' if initial else 'Package checks')
    controls, results = {}, {}
    samples = [(host, name) for host in HOSTS for name in NAMES]
    hosts = [h for h, _ in samples]
    visits = observations(raw, hosts, LABEL, original=True)
    peer = load('E100b')
    require((peer['question'], peer['method'], peer['links']) == ('Q03.1', 'M03.3b', False), 'unpaired features')
    pairs = observations(peer, hosts, LABEL)
    for (host, name), (row, cells, pixels), (other, compared, crop) in zip(samples, visits, pairs, strict=True):
        require(other['emitted'] == row['emitted'] and other['name'] == name, 'different intervention')
        results[host+'/'+name+'/independent'] = cells == compared and crop == pixels
        styles = {'plain': (0, 0, 0), 'single': SINGLE, 'requested': RICH}[name]
        require(row['name'] == name and row['emitted'] == stimulus(styles), 'stimulus')
        if name == 'requested':
            styles = {'tmux': (1, 0, 0), 'screen': SINGLE}.get(host, RICH)
        actual = [(c[0], c[1]) for c in cells]
        ok = actual == grid(styles, host == 'screen' and name == 'requested')
        if host == 'direct':
            require(ok and pixels not in controls.values(), 'direct control')
            controls[name] = pixels
        if name != 'requested':
            require(ok and pixels == controls[name], 'plain or single control')
        else:
            results[host+'/raw'] = ok and (pixels == controls[name] if styles == RICH else pixels != controls[name])
    for row, cells, pixels in observations(trial, HOSTS, LABEL, original=initial):
        host = row['host']
        styles = RICH if host in ('direct', 'styled') else SINGLE
        require(type(row['ns']) is int and row['ns'] > 0, 'timing')
        choices = []
        for op, answer in zip(('underline.single', 'underline.double', 'underline.curly'), row['answers'], strict=True):
            require(answer['operation'] == op, 'order')
            action = answer['action']
            choices.append({'underline.single': 1, 'underline.double': 2, 'underline.curly': 3, 'plain': 0}[
                action['encoding'] if action['kind'] == 'use' else action['text']])
        require(row['emitted'] == stimulus(choices), 'decision and encoder disagree')
        results[host+'/installed'] = (tuple(choices) == styles and [(c[0], c[1]) for c in cells] == grid(styles)
                                      and pixels == controls['requested' if styles == RICH else 'single'])
    return results


if __name__ == '__main__':
    require(all(read(load('E100'), load('E101'), initial=True).values()), 'initial caller')
    outcomes = read(load('E100'), load('E101b'))
    print('Differing frames', [name for name, ok in outcomes.items() if not ok])
    require(all(outcomes.values()), 'contrary shape')
