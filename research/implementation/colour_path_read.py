"""M30.3 and M30.4. Compare recorded decisions, independent streams and stored cells without the detector."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import ROOT, digest, receipt, require, same_json, swatches

PLAIN = [0, -1]
RGB = [[50331648, 0x5e87af], [50331648, 0x6087af]]
INDEXED = [[33554432, 67]] * 2
MACHINE = b'{"ok":true}\n'


def duration(ns):
    return type(ns) is int and ns > 0


def treatments():
    for name in ('preserve', 'quoted', 'strip', 'cube', 'missing', 'split', 'shared'):
        if name in ('preserve', 'quoted', 'strip', 'cube'):
            yield name, 'control'
        for mode in ('incumbent', 'bare', 'complete'):
            yield name, mode


def treatment(row, name, mode):
    options = ['-FX' if name == 'quoted' else '-FRX']
    modes = 'unknown' if name == 'missing' else options
    pager = dict(kind='less', output='tty', version='668', options=modes)
    hops = [dict(kind='quantize', palette='xterm-256'), pager] if name == 'cube' else [pager]
    formatter = dict(colour='strip' if name == 'strip' else 'preserve')
    env = dict(TERM='xterm-256color', COLORTERM='truecolor')
    if name in ('shared', 'split'):
        env['FORCE_COLOR'] = '3'
    stimulus = dict(hops=hops, formatter=formatter, mode=mode, overlap='machine' if name == 'shared' else 'separate')
    require((row['name'], row['mode'], row['env'], row['stimulus']) == (name, mode, env, stimulus), 'treatment')
    return options


def decision(row, name, mode):
    if mode == 'control':
        return 'rgb', True
    shared = name == 'shared'
    forced = name in ('split', 'shared')
    report = row['report']
    require(same_json(row['exit'], 0) and row['merged'] is shared and duration(report['ns']) and
            same_json(report['pipes'], [True, True]), 'caller setup')
    encoding = {'preserve': 'rgb', 'cube': 'indexed', 'split': 'rgb', 'shared': 'reroute'}.get(name, 'plain')
    cause = {'quoted': 'path.blocked', 'strip': 'formatter.strip', 'missing': 'path.unknown',
             'shared': 'sink.shared-machine', 'split': 'colour.forced'}.get(name, 'colour.pager')
    if mode == 'bare' and not forced:
        encoding, cause = 'plain', 'sink.redirected'
    fallback = encoding in ('plain', 'reroute')
    action = dict(kind='fallback', text=encoding) if fallback else dict(kind='use', encoding=encoding)
    expected = dict(action=action, ns=report['ns'], pipes=[True, True])
    if mode != 'incumbent':
        expected.update(reason=cause, requested='rgb' if forced else 'auto',
                        inferred='unknown' if mode == 'bare' else 'rgb')
        action.update(dict(cause=cause) if fallback else dict(forced=forced))
    actual = report['action']
    fields = {'kind', 'text' if actual['kind'] == 'fallback' else 'encoding'}
    if mode != 'incumbent':
        fields.add('cause' if actual['kind'] == 'fallback' else 'forced')
    require(fields <= actual.keys() and expected.keys() <= report.keys(), 'partial report')
    machine = bytes.fromhex(row['machine'])
    return encoding, same_json(report, expected) and machine == MACHINE


def frame(raw):
    require(raw.endswith(b'\n'), 'line boundary')
    return swatches(raw[:-1])


def receive(pager, display, options, level):
    require(pager['options'] == options and same_json(pager['grid'], [24, 80]) and
            same_json(pager['exit'], 0) and pager['errors'] == '' and duration(pager['ns']), 'pager setup')
    require(pager['restored'] is True and same_json(pager['pending'], 0), 'terminal restoration')
    for index, before, after in pager['changes']:
        require(same_json(index, 3) and int(before) ^ int(after) == 0x20000000, 'unexpected terminal change')
    require(display['hex'] == pager['output'] and duration(display['ns']), 'observer input')
    data = bytes.fromhex(pager['output'])
    prefix = b'\x1b[?1h\x1b=\r'
    suffix = (b'\x1b[m' if options == ['-FRX'] else b'') + b'\r\n\r\x1b[K\x1b[?1l\x1b>'
    require(data.startswith(prefix) and data.endswith(suffix), 'pager frame')
    payload = data[len(prefix):-len(suffix)]
    line, = display['rows']
    text, colours = line['text'], line['foreground']
    require(same_json(line['y'], 0) and text.startswith('P') and text.endswith('.END') and
            len(text) == len(colours) and same_json(colours[0], PLAIN) and same_json(colours[-4:], [PLAIN]*4),
            'neighbours or reset')
    # [LAW:parse-dont-validate] Read the literal notation even on an unexpected arm.
    if b'\x1b[7mESC\x1b[27m' in payload:
        escaped = b'PESC[38;2;94;135;175mRESC[38;2;96;135;175mTESC[0m.END'
        return level == 'quoted' and payload == escaped.replace(b'ESC', b'\x1b[7mESC\x1b[27m') and text == escaped.decode() and \
            same_json(colours, [PLAIN]*len(text))
    if level == 'quoted':
        return False
    stored = {'rgb': RGB, 'indexed': INDEXED, 'plain': [PLAIN, PLAIN]}[level]
    return swatches(payload) == level and text == 'PRT.END' and same_json(colours[1:3], stored)


def read(data):
    initial = data['method'] == 'M30.3'
    earlier = ('ed5300c5f44d635cc9e22916f7b93b5ac407971f8d490e6080fedd0a3e0d6764',
               '19de3323b327a2f583efeaf1110c9255c1fc9fb1cf0cb026b92d092fed2566b9')
    receipt(data, ('Q30.1', 'M30.3' if initial else 'M30.4'), 'D3.2.md', 'colour_path', '0.23.0',
            'Initial checks' if initial else 'Package checks', earlier if initial else None)
    require(duration(data['elapsed_ns']), 'elapsed time')
    display = data['display']
    require(data['less'].startswith('less 668 ') and data['system'].startswith('macOS-27.3-') and
            data['node'] == 'v26.15.0' and display['version'] == '6.0.0' and display['disposed'] is True and
            display['engine'] == '17a90b650cf6b77cce2b98c4063884d43545e4ce177a54b76ccfc906f1aacaed' and
            data['observer'] == digest(ROOT/'display/colour-path.mjs') and
            data['lock'] == digest(ROOT/'display/package-lock.json'), 'observer setup')
    frames = iter(display['results'])
    results = {}
    for row, (name, mode) in zip(data['rows'], treatments(), strict=True):
        options = treatment(row, name, mode)
        level, correct = decision(row, name, mode)
        key = name+' '+mode
        raw = bytes.fromhex(row['producer'])
        if name == 'shared':
            require('pager' not in row and 'converted' not in row and 'formatted' not in row, 'shared route')
            results[key] = correct and not raw
            continue
        # [LAW:verifiable-goals] Inspect every boundary even when an earlier answer was already contrary.
        wanted = 'plain' if name == 'strip' else level
        delivered = 'indexed' if name == 'cube' and wanted == 'rgb' else wanted
        final = 'quoted' if name == 'quoted' and delivered == 'rgb' else delivered
        observed = (frame(raw), frame(bytes.fromhex(row['formatted'])), frame(bytes.fromhex(row['converted'])))
        stored = receive(row['pager'], next(frames), options, final)
        matches = correct and observed == (level, wanted, delivered) and stored
        if mode == 'control':
            require(matches, 'stage control '+name)
        results[key] = matches
    require(not list(frames), 'extra frame')
    return results


if __name__ == '__main__':
    results = read(json.loads(Path(sys.argv[1]).read_bytes()))
    failed = [key for key, passed in results.items() if not passed]
    if failed:
        raise SystemExit('Contrary: '+', '.join(failed))
    print('21 caller decisions, four independent controls and 22 PTY frames verified.')
