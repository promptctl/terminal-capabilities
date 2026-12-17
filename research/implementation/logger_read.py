"""M20.3. Read the final grid and each complete descriptor, without the package."""
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_records import ROOT, HERE, receipt, require, same_json, digest

URL = 'https://example.org/help'
PILOT = ('a873cf7e1149a151d375b8f890cde93bd19cd178d43d0fb8c5352e80a3e26a5f',
         'e10404546e20dbc57deef9073eff7ca0080c879bab187d7a5d26fa4d6909253c')
PAGER = dict(kind='less', options=['-FRX'], output='tty', version='668')


def controls(data, pilot, heading):
    receipt(data, ('Q20.1', 'M20.3' if pilot else 'M20.3b'), 'D4.3.md', 'logger', '0.26.0',
            'Initial checks' if pilot else heading, PILOT if pilot else None)
    observer = ('680ae72a3d1e93f77df52f0bc754d1e0ec6e8e2d82edcbb38f62fb92423c16d1'
                if pilot else digest(ROOT/'display/logger.mjs'))
    npm = json.loads((ROOT/'evidence/E15.json').read_bytes())['npm_sha256']
    tools = {key: npm[key] for key in ('lib/utils/display.js', 'lib/utils/format.js')}
    tools['node_modules/proc-log/lib/index.js'] = '2251aa02ae472e0174b94f37bcbf433f7f2decc77edb5c7b6c56a4a3d90f7c72'
    require(data['observer'] == observer and data['tools'] == tools and data['npm'] == '11.21.3' and
            data['stage'] == digest(HERE/'colour_path.py') and data['helper'] == digest(ROOT/'npm_field.py') and
            data['engine'] == '6.0.0' and data['less'].startswith('less 668 '), 'tools')
    require(len(data['rows']) == 21 and len(data['grids']) == (21 if pilot else 22), 'matrix')
    if not pilot:
        require(data['grids'][-1] == dict(rows=[], labels=[], viewportY=1), 'scrollback control')


def stream(sink, tty):
    raw = sink['utf8']
    require(sink['kind'] == ('pty' if tty else 'pipe') and sink['grid'] == ([80, 24] if tty else None)
            and sink['eof'] is True and sink['replacements'] == 0 and sink['end_ns'] > 0 and
            len(raw.encode()) == sink['bytes'] == sum(n for _, n in sink['reads']), 'incomplete stream')
    return raw


def check(row, grid, logger, tty, ci, paged, raw=False, alias=False, spare=False, ok=False):
    launch = row['launch']
    extra = launch['spare']
    require((type(extra) is int and extra > 2) if spare else extra is None, 'spare')
    require(same_json(launch, dict(logger=logger, pager=PAGER if paged else None, raw=raw, alias=alias, spare=extra))
            and same_json(row['tty'], [False, tty] + ([True] if spare else [])) and row['ci'] is ci and
            row['env'] == (dict(TERM='xterm-256color') | (dict(CI='1') if ci else {})), 'launch')
    require(row['cleaned'] is True and row['elapsed'] >= row['ns'] > 0 and
            row['manifest'] == dict(dependencies={} if ok else {'tc-absent': '2.0.0'}), 'fixture')
    sinks = row['sinks']
    require(set(sinks) == ({'report', 'human'} if not alias else {'report', 'spare'} if spare else {'report'}), 'alias')
    message = 'ok' if ok else 'missing tc-absent'
    report = dict(diagnosis=message, missing=[] if ok else ['tc-absent'], url=URL)
    machine = stream(sinks['report'], False)
    clean = machine == json.dumps(report, separators=(',', ':')) + '\n' and same_json(row['exit'], 0 if ok else 1)
    decision = row['decision']
    stage = row['pager']
    if not paged:
        require(stage is None, 'unexpected pager')
    if alias and not spare:
        return clean and decision == dict(kind='decline') and grid['rows'] == grid['labels'] == []
    emitted = stream(sinks['spare' if spare else 'human'], tty or spare)
    if paged:
        require(stage['options'] == PAGER['options'] and stage['grid'] == [24, 80] and stage['restored'] is True
                and same_json(stage['pending'], 0) and stage['errors'] == '' and stage['exit'] == 0 and stage['ns'] > 0,
                'pager restoration')
    terminal = tty or spare or paged
    quote = logger and not spare
    ink = terminal and not ci
    linked = terminal and not quote
    prefix = ('npm error ' if quote else '') + message + ' ['
    label = '\x1b[38;5;67mthere\x1b[0m' if ink else 'there'
    if linked or raw:
        esc = '^[' if quote else '\x1b'
        label = esc+']8;;'+URL+esc+'\\'+label+esc+']8;;'+esc+'\\'
    suffix = ']END ' + URL
    expected = prefix+label+suffix
    matches = emitted == expected + ('\r\n' if tty or spare else '\n')
    if raw:
        require(matches and clean, 'logger calibration')
    else:
        status, rule = ('replay', 'replay') if paged else ('enabled', 'terminal') if terminal else ('disabled', 'redirected')
        vt = dict(action='controls' if terminal else 'literal', status=status, rule='vt.'+rule, platform='posix',
                  transport='pty' if tty or spare else 'pipe')
        colour = dict(kind='use', encoding='indexed', forced=False) if ink else dict(
            kind='fallback', text='plain', cause='sink.ci' if terminal else 'vt.redirected')
        link = dict(kind='use', forced=True, text='include-url', encoding='osc8',
                    route=[dict(kind='unknown' if paged else 'native', at=0)]) if linked else dict(
                        kind='fallback', text='plain-url', cause='formatter.escape' if quote else 'vt.redirected')
        matches &= same_json(decision, dict(kind='write', index=2 if spare else 1, vt=vt, link=link, colour=colour))
    if paged:
        # [LAW:verifiable-goals] Follow the actual message through less as well as the grid.
        visible = bytes.fromhex(stage['output'])
        end_link = b'\x1b]8;;\x1b\\' if linked else b''
        frame = b'\x1b[?1h\x1b=\r'+expected.encode()+b'\x1b[m'+end_link+b'\r\n\r\x1b[K\x1b[?1l\x1b>'
        matches &= visible == frame
        for index, before, after in stage['changes']:
            require(index == 3 and int(before) ^ int(after) == 0x20000000, 'unexpected terminal change')
    if raw and quote:
        quoted = expected.replace('\x1b[38;5;67m', '').replace('\x1b[0m', '')
        require(grid['rows'] == [quoted[:80], quoted[80:]] and grid['labels'] == [], 'logger quote')
        return True
    boundary = [None, None]
    cell = [67 if ink else None, URL if linked else None]
    cells = [[boundary]+[cell]*5+[boundary]]
    result = clean and matches and grid['rows'] == [prefix+'there'+suffix] and same_json(grid['labels'], cells)
    if raw:
        require(result, 'direct control')
    return result


def read(data, pilot=False, heading='Package checks'):
    controls(data, pilot, heading)
    def row(i, *args, **kwargs):
        return check(data['rows'][i], data['grids'][i], *args, **kwargs)
    for i in range(2):
        row(i, bool(i), True, False, False, raw=True)
    results = [row(i, *args) for i, args in enumerate(product([False, True], repeat=4), 2)]
    results.extend(row(18+int(spare), True, False, False, False, alias=True, spare=spare) for spare in (False, True))
    return results + [row(20, False, False, False, False, ok=True)]


if __name__ == '__main__':
    for key in ('E95', 'E95b', 'E95c', 'E95d'):
        outcomes = read(json.loads((ROOT/'evidence'/f'{key}.json').read_bytes()), key == 'E95', {'E95b': 'Viewport checks', 'E95c': 'Shared environment checks'}.get(key, 'Package checks'))
        require(all(outcomes), str(outcomes))
        print(key, 'two calibration controls and 19 complete invocations matched')
