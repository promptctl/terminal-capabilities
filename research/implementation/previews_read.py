"""Recover tile bounds and palette from the displayed RGB pixels without a browser."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).parents[1]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def bounds(row):
    w, h = row['width'], row['height']
    raw = zlib.decompress(b64decode(row['pixels'], validate=True))
    require(w > 0 and h > 0 and len(raw) == w*h*4 and raw[3::4].count(255) == w*h, 'raster')
    require(abs(w-row['clip']['width']) < 2 and abs(h-row['clip']['height']) < 2, 'calibration')
    coloured = [(n % w, n // w, r > g) for n, (r, g, b) in
                enumerate(zip(raw[::4], raw[1::4], raw[2::4])) if b > 200 and abs(r-g) > 100]
    if not coloured:
        return None
    xs, ys, magenta = zip(*coloured)
    return (min(xs), min(ys), max(xs)+1, max(ys)+1, sum(magenta), len(xs)-sum(magenta))


def read(run):
    require(run['disconnected'] and not run['errors'] and run['question'] == 'Q10.1', 'host')
    for path, key in [('previews/collect.mjs','recorder_sha256'), ('foundations/chrome.mjs','harness_sha256'),
                      ('foundations/package-lock.json','lock_sha256'), ('previews/package-lock.json','preview_lock')]:
        require(sha256((ROOT/path).read_bytes()).hexdigest() == run[key], 'instrument')
    sixel = run['method'] == 'M10.2'
    require(sixel or run['method'] == 'M10.4', 'method')
    trials = {t['name']: t for t in run['trials']}
    expected = {'enabled','disabled','filter','fixed'} if sixel else {
        'cell','pixel','oversize','native-parts','joined','download'}
    require(set(trials) == expected and len(trials) == len(run['trials']), 'matrix')
    result = {}
    for name, t in trials.items():
        rows = t['rows']
        require(t['disposed'] and [r['stage'] for r in rows] ==
                ['baseline','place','refresh','scroll','resize','erase'], 'cleanup')
        require(all(r['ms'] > 0 and '[text]' in r['text'] for r in rows[:-1])
                and '[text] AFTER' in rows[-1]['text'], 'text control')
        require([r['grid'] for r in rows] == [[24,8]]*4 + [[28,10]]*2
                and rows[0]['cursor'] == [3,7], 'grid')
        strings = t['strings']
        if sixel:
            require(t['options']['sixelSupport'] == (name != 'disabled') and
                    t['options']['sixelScrolling'] == (name != 'fixed') and
                    strings == trials['enabled']['strings'] and strings[0].startswith(chr(27)+'Pq'), 'sixel setup')
        else:
            require(t.get('limit') == (128 if name in ('oversize','joined','native-parts') else None), 'limit')
            require(('inline=0' in strings[0]) == (name == 'download'), 'intent')
        allowed = [s for s in strings if name != 'filter' and len(s) <= t.get('limit', float('inf'))]
        require(len(allowed) == t['accepted'] and t['downloads'] == int(name == 'download'), 'sink')
        sent = [] if name == 'download' else trials['cell']['strings'] if name == 'joined' else allowed
        require(t['delivered'] == sent and ''.join(sent) == rows[1]['data'], 'received')
        boxes = [bounds(r) for r in rows]
        require(boxes[0] is None and boxes[-1] is None, 'residual tile')
        result[name] = dict(boxes=boxes[1:-1], cursor=rows[1]['cursor'], replies=t['replies'],
                            scroll=[r['base'] for r in rows])
    positive = result['enabled' if sixel else 'pixel']['boxes'][0]
    require(positive and positive[4:] == (432,432), 'two-colour control')
    if sixel:
        require(result['enabled']['replies'] == result['filter']['replies'] and
                ';4;' in ''.join(result['enabled']['replies']), 'advertisement')
    else:
        require(trials['oversize']['strings'] == trials['cell']['strings'] and
                trials['native-parts']['strings'] == trials['joined']['strings'], 'matched payload')
    return result


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        for name, row in read(json.loads(Path(arg).read_bytes())).items():
            print(name, row)
