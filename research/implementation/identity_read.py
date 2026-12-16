"""M07.5 replay without a terminal, the detector or npm."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import ROOT, alacritty, installed, require, same_json, vte

LINUX = {'foundations/linux/evidence/ubuntu-24.04/E23.json': '0.76.0',
         'foundations/linux/evidence/ubuntu-26.04/E23.json': '0.84.0'}


def read(record):
    files = ['evidence/E09.json', 'evidence/E06.json', 'foundations/builds/E28b.json',
             'foundations/builds/E28e.json', *LINUX]
    tags, pane, grid, repeat, *hosts = installed(record, 'Q07.1', 'M07.5', 'identity', files)
    rows = iter(record['rows'])
    results = {}

    def compare(key, request, support='unknown', point=None):
        row = next(rows, None)
        require(row and same_json(request, row['request']), 'treatment '+key)
        result = row['result']
        require(result['retired'] is True and result['status'] == 'closed', 'cleanup')
        passive, current = result['passive'], result['current']
        require(passive['advice']['support'] == ('supported' if request.get('hint') else 'unknown') and
                passive['observedSupport'] == current['observedSupport'] == 'unknown', 'baseline')
        advice = current['advice']
        usable = support == 'supported' and not request.get('pane')
        parser = current.get('parser')
        if point:
            product, version, source, finding = point
            matched = (parser and parser['product'] == product and parser['version'] == version and
                       parser['source'] == source and same_json(parser['at'], request.get('responder', 0)) and
                       parser['inferred'] == support and
                       [r['citation']['finding'] for r in parser['rules']] == [finding])
        else:
            matched = parser is None
        results[key] = bool(matched and advice['support'] == support and
                            current['delivery']['outcome'] == ('unknown' if request.get('pane') else 'delivered') and
                            (advice['action']['kind'], advice['action']['text']) ==
                            (('use', 'include-url') if usable else ('fallback', 'plain-url')))
    for name, supported, controls in alacritty(tags, [grid, repeat]):
        results[name+' cells'] = controls
        compare(name, dict(executable=name), 'supported' if supported else 'unsupported',
                ('alacritty', name.split()[1], 'declared', 'F07'))
    for suffix in ['0.11.0 (8dbaa0c)', '0.11.1 (8dbaa0b)', '0.11.0 (8dbaa0b) fork', '0..11']:
        compare(suffix, dict(executable='alacritty '+suffix, hint=True))
    for path, host in zip(LINUX, hosts, strict=True):
        version = LINUX[path]
        frame, results[version+' policy'] = vte(host, ROOT/path, version)
        point = ('vte', version, 'injected', 'F86')
        compare(version, dict(frame=frame, responder=0), 'supported', point)
        compare(version+' unbound', dict(frame=frame))
        compare(version+' pane', dict(frame=frame, responder=0, pane=True))
        compare(version+' outer', dict(frame=frame, responder=1, pane=True), 'supported', point)
    tmux, = [r for r in pane['cases'] if r['case'] == 'tmux-inside-screen']
    reply, = [p for p in tmux['child']['probes'] if p['name'] == 'xtversion']
    wire = bytes.fromhex(reply['reply_hex'])
    require(wire == b'\x1bP>|tmux 3.8a\x1b\\', 'E06 pane')
    compare('E06', dict(frame=wire.hex(), responder=0, pane=True))
    require(not list(rows), 'extra rows')
    return results


if __name__ == '__main__':
    for name, agrees in read(json.loads(Path(sys.argv[1]).read_bytes())).items():
        print(name, 'agrees' if agrees else 'contrary')
