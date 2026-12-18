"""M03.4. Reconstruct the SGR experiment without importing the package or its writer."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe_read import HERE, HOSTS, load, digest, require, observations, installed

TEXT = 'P[AWWXXWWZ]END'
SHAPES = {'single': 1, 'curly': 3}
PLAIN = ('plain', 'untreated')
TREATMENTS = [PLAIN] + [(style, change) for style in SHAPES
                       for change in ('untreated', 'before', 'keep', '59', '24', 'full')]


def emitted(shape, change):
    begin = {'plain': '', 'single': '4', 'curly': '4:3'}[shape]
    red = '58:2::255:0:0'
    codes = [[], [], ['33'], [begin], [], [], [], ['36', begin], [], ['24'], ['0'], [], [], []]
    if change not in ('untreated', 'untinted'):
        codes[2 if change == 'before' else 3].append(red)
    if change == 'untinted':
        codes[5] = ['24']
    elif change in ('59', '24', 'full'):
        codes[5] = ['0', '33'] if change == 'full' else [change]
    return ''.join(''.join('\x1b['+s+'m' for s in controls if s)+ch
                   for controls, ch in zip(codes, TEXT, strict=True)).encode().hex()


def region(pixels, start, end):
    return b''.join(pixels[4*(y*184+round(start*13.2)+2):4*(y*184+round(end*13.2)-2)] for y in range(25))


def red(crop):
    return any(r > 100 and g == b == 0 for r, g, b in zip(crop[::4], crop[1::4], crop[2::4]))


def cell(fg, style=0, rgb=None):
    return [style, False, fg if rgb is None else rgb, rgb is not None, fg, None]


def read(raw, trial, heading='Package checks'):
    require((raw['question'], raw['method'], raw['recorder']) == ('Q03.1', 'M03.4', digest(HERE/'tint.py')),
            'registration')
    installed(trial, 'D5.2.md', '0.28.0', 'tint.mjs', 'tint.py', 'M03.4', heading=heading)
    checks, seen = {}, {}
    hosts = [h for h in HOSTS for _ in TREATMENTS]
    for (row, cells, pixels), (style, change) in zip(observations(raw, hosts, TEXT), TREATMENTS*4, strict=True):
        h = row['host']
        require((row['shape'], row['change'], row['emitted']) == (style, change, emitted(style, change)), 'stimulus')
        seen[h, style, change] = cells, pixels
        if style == 'plain':
            expected = [cell(-1)]*2+[cell(3)]*5+[cell(6)]*3+[cell(-1)]*4
            require(cells == expected and not red(pixels) and pixels == seen[('direct',)+PLAIN][1], 'plain control')
            continue
        key = '/'.join((h, style, change))
        number = SHAPES[style]
        base, paint = seen[h, style, 'untreated']
        clean, blank = seen[(h,)+PLAIN]
        outer = cells[:2]+cells[10:] == [cell(-1)]*6 and region(pixels, 10, 14) == region(blank, 10, 14)
        first, middle, last = [region(pixels, i, i+2) for i in (3, 5, 7)]
        frame = bytes.fromhex(row['frame_hex'])
        if h == 'direct':
            hue = None if change == 'untreated' else 0xff0000
            later = 0xffffff if change == '59' else None if change == 'full' else hue
            hidden = change in ('24', 'full')
            expected = [cell(3), *[cell(3, number, hue)]*2,
                        *[cell(3) if hidden else cell(3, number, later)]*2,
                        *[cell(6, number, later)]*2, cell(6)]
            checks[key+'/cells'] = outer and cells[2:10] == expected
            checks[key+'/paint'] = (red(first) == bool(hue) and first != region(blank, 3, 5) and
                red(middle) == (not hidden and later == 0xff0000) and
                (middle == region(blank, 5, 7)) == hidden and
                (change != '59' or middle != region(paint, 5, 7)) and red(last) == (later == 0xff0000) and
                (last == region(paint, 7, 9)) == (later is None) and last != region(blank, 7, 9))
        elif h == 'tmux':
            reference = seen['direct', style, 'full' if change in ('24', 'full') else 'untreated']
            if style == 'curly':
                reference = clean, blank
            checks[key] = (b'[58:' not in frame and cells[5:] == reference[0][5:] and cells[:5] == base[:5]
                           and region(pixels, 5, 14) == region(reference[1], 5, 14)
                           and first == region(paint, 3, 5) and not red(pixels))
        elif h == 'styled':
            reference, reference_paint = seen['direct', style, change]
            # Black on black matches a plain crop, even when the parser stores an active line.
            expected = [cell(c[4], number, 0) if c[2] == 0xff0000 else c for c in reference]
            checks[key] = (outer and cells == expected and not red(pixels)
                and (change == 'untreated' or b'[58:2:255:0:0m' in frame)
                and (change != '59' or b'[59mXX' in frame)
                and all(region(pixels, i, i+2) ==
                        region(blank if expected[i][3] and expected[i][2] == 0 else reference_paint, i, i+2)
                        for i in (3, 5, 7)))
        else:
            inverse = style == 'curly'
            fg = 3 if change == 'untreated' else -1
            active = change in ('before', 'untreated')
            line = [1, inverse, fg, False, fg, None] if active else cell(-1)
            expected = [cell(-1 if change == 'before' else 3)]+[line]*2
            expected += [cell(3) if change == 'full' else line]*2
            expected += [[1, inverse, 6, False, 6, None]]*2+[[0, inverse, 6, False, 6, None]]
            checks[key] = (outer and not red(pixels) and cells[2:10] == expected
                and last == region(paint, 7, 9) and (change == 'untreated' or first != region(paint, 3, 5)))
    for (row, cells, pixels), shape in zip(observations(trial, [h for h in HOSTS for _ in SHAPES], TEXT),
                                           list(SHAPES)*4, strict=True):
        h = row['host']
        require(row['shape'] == shape and row['ns'] > 0, 'installed case')
        tint, restore, hide, line = row['answers']
        chosen = 'single' if h in ('tmux', 'screen') else shape
        action = line['action']
        first, paint = seen['direct', chosen, 'full' if h == 'direct' else 'untreated']
        plain, blank = seen[('direct',)+PLAIN]
        checks[h+'/'+shape+'/installed'] = (
            (tint['action']['kind'] == 'use') == (h == 'direct') and restore['action']['kind'] == 'fallback'
            and hide['action']['kind'] == 'use' and action.get('encoding', action.get('text')) == 'underline.'+chosen
            and row['emitted'] == emitted(chosen, 'full' if h == 'direct' else 'untinted')
            and cells == first[:5]+plain[5:7]+first[7:]
            and region(pixels, 9, 14) == region(blank, 9, 14)
            and all(region(pixels, i, j) == region(expected, i, j)
                    for i, j, expected in [(0, 5, paint), (5, 7, blank), (7, 14, seen['direct', chosen, 'full'][1])]))
    return checks


if __name__ == '__main__':
    initial = read(load('E102'), load('E103'), 'First checks')
    result = {'initial/'+k: v for k,v in initial.items() if k.endswith('/installed')}
    revised = read(load('E102'), load('E103b'), 'Second checks')
    result.update({'revised/'+k: v for k,v in revised.items() if k.endswith('/installed')})
    result.update(read(load('E102'), load('E103c')))
    failed = [k for k,v in result.items() if not v]
    print(len(result), 'comparisons. Challenged', failed)
    sys.exit(bool(failed))
