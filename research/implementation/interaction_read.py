"""Offline cell, pixel and handoff comparisons. No detector or renderer imports."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'foundations'))
from observe import children, require, stripe
from colour.read import reply


def sources(record):
    if record['method'] == 'M22.2':
        files = [('recorder_sha256', 'implementation/frame.py'), ('harness_sha256', 'foundations/surface.py')]
    else:
        require(record["engine"] == "6.0.0" and record["disconnected"], "widget or browser")
        files = [('recorder', 'display/interaction.mjs'), ('lock', 'display/package-lock.json')]
    for key, filename in files:
        require(record[key] == sha256((ROOT / filename).read_bytes()).hexdigest(), "source")


def widgets(record):
    sources(record)
    for row in record['runs']:
        require(row['closed'] and not row['errors'] and row['result']['disposed'], 'widget cleanup')
        yield row['variant'], row['result']


def screens(record):
    results = {}
    for case, log in widgets(record):
        require(log.get("cancelled", False) == (case == "cancel"), "interruption")
        main, final = log["main"], log["final"]
        require(main["type"] == 'normal' and not main["hidden"] and main["base"] == 1 and
                main["lines"] == ['HISTORY', 'MAIN', '', '', '', '', ''] and
                main["cursor"] == [3, 2], 'main sentinel')
        require(log['enter']['bytes'] == '\x1b[?1049h\x1b[?25l\x1b[2;3HA' and
                final['bytes'] == '\x1b[?25h' + ('' if case == 'omit' else '\x1b[?1049l'), 'transition')
        require(log['alternate']['lines'][-1] == 'ALT', 'alternate marker')
        cells = lambda key: log[key]["lines"]
        results[case] = dict(
            enter=log["enter"]["type"] == "alternate" and log["enter"]["hidden"],
            absolute=cells('enter')[1] == '  A' and log['enter']['cursor'] == [3, 1],
            relative=cells('move')[3] == '      B' and log['move']['cursor'] == [7, 3],
            saved=cells('saved')[3] == '      BC' and cells('saved')[0] == 'X',
            line=cells('line') == ['X', '  A', '', '', '', ''],
            display=cells('display') == ['X', '', '', '', '', ''],
            scroll=cells('scroll') == ['X', '3', '4', '5', 'G', ''],
            wrap=cells('wrap')[:2] == ['X          W', 'Z'],
            nowrap=cells('nowrap')[3:5] == ['5          Z', 'G'],
            visible=not final['hidden'],
            restored=all(main[k] == final[k] for k in ('lines', 'type', 'base', 'cursor')))
    require(list(results) == ['normal', 'cancel', 'omit'], 'unpaired screens')
    return results


def mode(raw):
    if not raw:
        return None
    m = re.fullmatch(rb"\x1b\[\?2026;([0-4])\$y", bytes.fromhex(raw))
    require(m, "ambiguous reply")
    return int(m[1])


def frames(record):
    sources(record)
    results = {}
    for route, row in children(record):
        require(row['pixels_sha256'] == sha256((ROOT/'foundations/colour/collect.py').read_bytes()).hexdigest(), 'observer')
        require(reply(row["initial"], b"\x1b[3;7H\x1b[6n") == b"\x1b[3;7R", 'startup')
        require([f['interrupted'] for f in row['frames']] == [False, True], 'interruption')
        results[route] = []
        for f in row['frames']:
            require([bytes.fromhex(raw) for raw, _ in f['writes']] == [
                b"\x1b[H\x1b[48;2;0;240;32m          \x1b[0m\r\n\x1b[2K\x1b[?2026$p",
                b"\x1b[?2026hFRAME\x1b[?2026$p", b"\x1b[?2026l"], 'writes')
            require(reply(f['cursor'], b'\x1b[6n') == b'\x1b[2;6R', 'cursor')
            ink = []
            last = 0
            for (_, at), stage in zip(f['writes'], ['baseline', 'open', 'closed']):
                observation = f['images'][stage]
                require(last < at < observation['start'] < observation['end'], 'sample order')
                last = observation['end']
                pixels = observation['pixels']
                w, h = stripe(pixels, 80)
                area = 5*w*h
                marked, *others = pixels['patches']
                require(len(others) == 5 and all(p == others[0] and p["count"] == area for p in others),
                        'negative space')
                require(0 < marked['count'] <= area and marked['dominant'] == others[0]['dominant'], 'background')
                ink.append(area - marked['count'])
            require(ink[0] == 0, 'baseline')
            results[route].append(dict(pre=mode(f['pre']), before=mode(f['before']), after=mode(f['after']),
                                       open_ink=ink[1], closed_ink=ink[2]))
    return results


def framed(text, enabled):
    return "\x1b[200~" + text + "\x1b[201~" if enabled else text


def events(record):
    results = []
    seen = set()
    for v, row in widgets(record):
        parent = [v['focus'], v['paste']]
        identity = (*parent, v["withhold"], v["cancel"])
        require(identity not in seen, 'duplicate')
        seen.add(identity)
        steps = iter(row['log'])
        initial = next(steps)
        require(initial['phase'] == 'parent' and initial['modes'] == parent, 'parent')
        for ending in ['suspend', 'cancel' if v['cancel'] else 'exit']:
            changed = []
            for mode, flag in zip((1004, 2004), parent):
                q = next(steps)
                require(q['phase'] == 'query' and q['sent'] == f'\x1b[?{mode}$p' and
                        q['data'] == f'\x1b[?{mode};{1 if flag else 2}$y', 'status')
                require(q['answer'] == ('' if v['withhold'] else q['data']), 'delivery')
                if not v['withhold'] and not flag:
                    step = next(steps)
                    require(step['phase'] == 'acquire' and step['sent'] == f'\x1b[?{mode}h', 'acquisition')
                    changed.append(mode)
            event, cleanup, successor = next(steps), next(steps), next(steps)
            require(event['phase'] == 'events' and cleanup['phase'] == ending and successor['phase'] == 'next',
                    'lifecycle')
            require(cleanup['sent'] == ''.join(f'\x1b[?{m}l' for m in reversed(changed)), 'release')
            expected = framed('a\x1b[?2004;1$yb', event['modes'][1])
            results.append(dict(
                focus=event['focusBytes'] == ('\x1b[I\x1b[O' if event['modes'][0] else ''),
                framing=event['data'] == expected and event['forwarded'] == event['focusBytes'] + expected,
                suppression=event['suppressed'] == expected, changed=changed,
                restored=cleanup['modes'] == successor['modes'] == parent,
                successor=successor['data'] == framed('next', parent[1])))
        require(next(steps, None) is None, 'trailing step')
    require(len(seen) == 16, 'incomplete matrix')
    return results


if __name__ == "__main__":
    for path in sys.argv[1:]:
        record = json.loads(Path(path).read_bytes())
        if record['method'] == 'M17.4':
            rows = events(record)
            print(path, len(rows), {k: sum(row[k] for row in rows) for k in rows[0] if k != 'changed'})
        else:
            print(path, {'M14.3': screens, 'M22.2': frames}[record['method']](record))
