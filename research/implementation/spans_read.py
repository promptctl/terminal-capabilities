"""Replay M03.5/M03.5b without executing the renderer or its catalogue."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe_read import HERE, HOSTS, digest, require, load, observations, installed

URI = 'https://example.org'
TEXT = f'P[there]({URI})[WW]END'
NAMES = ['plain', 'link', 'basic', 'indexed', 'single', 'linked', 'curly', 'tint']
EXTRA = ['yellow', 'red']
LINKS = ('link', 'linked', 'curly', 'tint', 'red')
LINES = ('single', 'linked', 'curly', 'tint', 'yellow', 'red')
BLANK = [0, False, -1, False, -1, None]


def stimulus(name):
    # [LAW:verifiable-goals] Reconstruct the application bytes independently from the registered treatments.
    codes = [] if name in ('plain', 'link') else ['33' if name in ('basic', 'yellow') else '38;5;226']
    if name in LINES:
        codes.append('4:3' if name in ('curly', 'tint') else '4')
    if name in ('tint', 'red'):
        codes.append('58:2::255:0:0')
    prefix = ''.join('\033['+code+'m' for code in codes)
    label = '\033]8;;'+URI+'\033\\there\033]8;;\033\\' if name in LINKS else 'there'
    suffix = '\033[0m' if codes else ''
    return ('P['+prefix+label+suffix+']('+URI+')[\033[36m\033[4mWW\033[0m]END').encode().hex()


def expect(host, name):
    link = URI if name in LINKS and host != 'screen' else None
    lost = host == 'tmux' and name in ('curly', 'tint')
    fg = -1 if name in ('plain', 'link') else 3 if name in ('basic', 'yellow') else 11 if host == 'screen' else 226
    style = 0 if name not in LINES or lost else 5 if link else 1
    rgb = name in ('red', 'tint') and host in ('direct', 'styled')
    hue = (0xff0000 if host == 'direct' else 0) if rgb else fg
    label = [style, host == 'screen' and name == 'curly', hue, rgb, fg, link]
    if host == 'screen' and name in ('red', 'tint'):
        label = BLANK
    return [BLANK]*2+[label]*5+[BLANK]*23+[[1, False, 6, False, 6, None]]*2+[BLANK]*4


def neighbours(pixels):
    # Exclude antialiased label boundaries and the first column of the resumed line.
    return b''.join(pixels[i:i+24*4]+pixels[i+95*4:i+396*4]+pixels[i+397*4:i+475*4]
                    for i in range(0, len(pixels), 475*4))


def read(raw, overlay, trial, heading='Package checks'):
    require(overlay['source'] == digest(HERE/'spans.py'), 'original controls')
    revised = heading != 'First checks'
    installed(trial, 'D5.3.md', '0.29.0', 'spans.mjs', 'span_trial.py' if revised else 'spans.py',
              'M03.5c' if revised else 'M03.5', heading=heading, original_caller=None if revised else
              '90f091dbc617ec53d0afbcb75a543d772d0d48577e569c0a8ef43e1f28adc2d0')
    checks, images = {}, {}
    for control, names, method, tool in [(raw, NAMES, 'M03.5', 'spans.py'), (overlay, EXTRA, 'M03.5b', 'overlay.py')]:
        require((control['question'], control['method'], control['recorder']) ==
                ('Q03.1', method, digest(HERE/tool)), 'instrument')
        hosts = [h for h in HOSTS for _ in names]
        for (row, cells, pixels), name in zip(observations(control, hosts, TEXT), names*4, strict=True):
            h = row['host']
            require(row['name'] == name and row['emitted'] == stimulus(name), 'raw treatment')
            images[h, name] = pixels
            plain = images['direct', 'plain']
            if name == 'plain':
                require(cells == expect(h, name) and pixels == plain, 'plain control')
            # Link-only isolates a split text run. Rounding shifts glyph pixels within the URL.
            same_run = plain if name == 'plain' or h == 'screen' and name in ('link','red','tint') else images['direct','link']
            checks[h+'/'+name] = (cells == expect(h, name) and neighbours(pixels) == neighbours(same_run)
                and all(pixels[i:i+9*4] == plain[i:i+9*4] for i in range(95*4, len(pixels), 475*4)))
    checks['direct/decoration'] = (images['direct', 'red'] == images['direct', 'tint'] != images['direct', 'curly']
        and images['direct', 'curly'] == images['direct', 'linked'] != images['direct', 'single'])
    c8 = trial['rows'][0]['c8']
    require(c8['caller'] == digest(HERE/'adopters.mjs') and
            [v['trial'] for v in c8['trials']] == ['disabled','prompt','late','error'], 'C8')
    checks['C8/discovery'] = all(v['initial']['style']['text'] == 'plain' and
        v['initial']['lineColour']['text'] == 'plain' and v['initial']['depth']['encoding'] == 'rgb' and
        v['initial']['span']['link']['text'] == 'include-url' for v in c8['trials'])
    rows = list(observations(trial, [*HOSTS]+['direct']*(4 if revised else 1), TEXT))
    for (row, cells, pixels), name in zip(rows[:5], ('red', 'linked', 'linked', 'yellow', 'linked'), strict=True):
        h, plan = row['host'], row['plan']
        require(row['ns'] > 0, 'elapsed')
        link = plan['link']
        checks[h+'/'+name+'/installed'] = (plan['kind'] == 'write' and
            link['text'] == ('plain-url' if h == 'screen' else 'include-url') and
            link.get('linkedUnderline') == (None if h == 'screen' else 'dashed') and
            plan['foreground'] == ('basic' if h == 'screen' else 'indexed') and plan['underline'] == 'underline.single'
            and plan['tint'] is (name == 'red') and plan['reset'] == 'style.reset' and
            plan.get('begin') == ('style.reset' if revised else None) and
            row['emitted'] == prepared(name, revised) and cells == expect(h, name) and pixels == images[h, name])
    first, last = trial['rows'][0], trial['rows'][4]
    checks['withdrawal'] = (last['withdrawn'] == 'xterm.js/6.0.0/underline.colour' and
                             last['plan'] == dict(first['plan'], tint=False))
    if revised:
        double, cells, pixels = rows[5]
        prefix = 'xterm.js/6.0.0/underline.'
        require(double['withdrawn'] == [dict(rule=prefix+k) for k in ('single', 'curly')], 'withdrawn shapes')
        checks['double'] = (double['plan'] == dict(first['plan'], underline='underline.double') and
            double['emitted'] == prepared('red', True).replace('1b5b346d', '1b5b343a326d', 1) and
            cells == expect('direct', 'red') and pixels == images['direct', 'red'])
        current = trial['inputs'][0]['target']
        for prepare, (row, cells, pixels) in zip((False, True), rows[6:], strict=True):
            require(row['input'] == dict(current, env=dict(current['env'], NO_COLOR='1')) and
                    row['prepare'] is prepare, 'colour opt-out')
            start = '\033[0m' if prepare else ''
            marked = 'P[\033[58:2::255:0:0m\033[24m'+start+'\033[4m\033]8;;'+URI+'\033\\there\033]8;;\033\\\033[0m'
            frame = marked+']('+URI+')[\033[36m\033[4mWW\033[0m]END'
            require(row['emitted'] == frame.encode().hex(), 'prior tint stimulus')
            expected = expect('direct', 'plain')
            expected[2:7] = [[5, False, -1 if prepare else 0xff0000, not prepare, -1, URI]]*5
            red = any(r > 100 and not g and not b for r,g,b in zip(pixels[::4], pixels[1::4], pixels[2::4]))
            checks['armed/'+str(prepare)] = (cells == expected and red != prepare and
                row['plan'] == dict(kind='write', link=first['plan']['link'], underline='underline.single',
                                    tint=False, begin='style.reset', reset='style.reset'))
    return checks


def prepared(name, revised):
    return ('505b1b5b306d'+stimulus(name)[4:]) if revised else stimulus(name)


if __name__ == '__main__':
    result = read(load('E104'), load('E104b'), load('E105c'))
    previous = read(load('E104'), load('E104b'), load('E105b'), 'Second checks')
    result.update({'second/'+k: v for k,v in previous.items() if k not in result or k.endswith('/installed')
                   or k in ('C8/discovery', 'double', 'withdrawal') or k.startswith('armed/')})
    original = read(load('E104'), load('E104b'), load('E105'), 'First checks')
    result.update({'first/'+k: v for k,v in original.items() if k.endswith('/installed')})
    failed = [k for k,v in result.items() if not v]
    print(len(result), 'comparisons. Challenged', failed)
    sys.exit(bool(failed))
