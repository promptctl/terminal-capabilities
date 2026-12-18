"""Check complete command, renderer and server outcomes outside the installed consumer."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
URL = 'https://example.org/dependencies'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def command(record):
    require(record["recorder"] == digest(HERE/'adopt_cli.py') and
            record['logger'] == digest(HERE/'adopt-cli.mjs') and
            record['source'] == digest(HERE.parent/'evidence/E15.json') and
            record['observer'] == digest(HERE.parent/'display/adopt-grid.mjs') and
            record['helper'] == digest(HERE.parent/'npm_field.py') and
            record['grid'] == digest(HERE.parent/'foundations/transport/grid.mjs'), "command source")
    expected = {(r, missing) for r in ['split', 'reverse', 'pipes', 'ci', 'pager', 'merged'] for missing in [True, False]}
    results = []
    for row in record['trials']:
        route, caller = row['route'], row['result']
        broken = bool(row['manifest'].get('dependencies'))
        require((route, broken) in expected, 'pair')
        expected.remove((route, broken))
        require(caller['control'] == [[0, 'read'], [1, 'write'], [2, 'write']], 'passive control')
        require(caller['tty'] == [False, route == 'reverse', route == 'split'] and
                caller['ci'] == (route == 'ci'), 'descriptors')
        for stream in [row['stdout']] + ([row['stderr']] if route != 'merged' else []):
            require(stream['eof'] and sum(n for _, n in stream['reads']) == stream['bytes'] ==
                    len(stream['utf8'].encode()), 'incomplete stream')
        machine = json.loads(row['stdout']['utf8'])
        diagnosis = 'missing tc-absent' if broken else 'ok'
        expected_report = dict(name='tc-fixture', missing=['tc-absent'] if broken else [], diagnosis=diagnosis, url=URL)
        if route == 'merged':
            human = row['stderr'] is None and caller['answer']['action'].get('text') == 'reroute'
        else:
            raw = row['stderr']['utf8']
            label, = row['terminal']['grid']['labels']
            links = label['links']
            human = (URL in raw and row['text'][0] == diagnosis + ' [there]END ' + URL and
                     links == ([None] + [URL]*5 + [None] if route == 'split' else [None]*7) and
                     ('\x1b' in raw) == (route == 'split'))
        results.append(dict(route=route, broken=broken, valid=machine == expected_report and
                            row['exit'] == int(broken), human=human, passive=not caller['passive'],
                            import_ns=caller['importNs'], answer_ns=caller['firstNs']))
    require(not expected, 'missing route')
    return results


def controlled(record):
    # [LAW:verifiable-goals] Preserve the seeded caller for the original 0.15.0 receipts only.
    caller = ('1db287bdaaeb43b6f1624db2a57f921bbbb14c129033f31d53dcafdad26c602d'
              if record['package'] == '0.15.0' else digest(HERE/'adopters.mjs'))
    require(record['recorder'] == digest(HERE/'adopters.py') and
            record['caller'] == caller and not record['exit'] and
            not record['diagnostics'], 'controlled trial')


def renderer(record):
    controlled(record)
    require(record['observer'] == digest(HERE.parent/'display/adopt-grid.mjs'), 'grid source')
    results = {}
    for row, frames in zip(record['result'], record['screens'], strict=True):
        name = row['trial']
        enabled, active = name != 'disabled', name in ['prompt', 'error']
        timeline = row['timeline']
        require(timeline[:2] == [['frame', 0, 'READY'], ['close', 0]] and
                frames[0]['rows'] == ['READY', ''] and frames[1]['rows'] == ['READY', 'INPUT'], 'first frame')
        require(len(frames) == len(row['output']) and row['count'] == int(enabled), 'owner')
        writes = [step[2] for step in timeline if step[0] == 'send']
        require(writes == (['1b5b3f323030342470'] if enabled else []), 'writes')
        statuses = [r.get('reason', r['kind']) for r in row['results']]
        received = bytes.fromhex(row['bytes'])
        plain = b'x\x1b[200~a\x1b[?2004;1$yb\x1b[201~'
        tail = b'\x1b[?2004;2$y' if name == 'late' else b''
        actions = [row[p]['mode']['kind'] for p in ('initial', 'revised', 'resumed')]
        results[name] = dict(
            interests=statuses == ['open-frame'] + (['cancelled'] + ['reply' if active else 'timeout']*2
                                                        if enabled else ['unpaired']*3),
            decisions=actions == ['preserve', 'pair' if active else 'preserve', 'preserve'],
            bytes=received == plain + tail + b'y',
            events=row['events'] == [{'text': 'x'}, {'paste': 'a\x1b[?2004;1$yb'}] +
                   ([{'unhandled': tail.decode()}] if tail else []) + [{'text': 'y'}],
            restored=not frames[-1]['paste'] and any(f['paste'] for f in frames) == active and
                     row['failed'] == (name == 'error') and
                     frames[-1]['rows'][1] == ('PASTE' if name == 'prompt' else 'INPUT'),
            clean=not row['timers'] and not row['active'] and not row['pending'])
    require(set(results) == {'prompt', 'late', 'disabled', 'error'}, 'trial matrix')
    return results


def server(record, audience):
    controlled(record)
    require(record['audience'] == digest(audience), 'source clients')
    observed = json.loads(audience.read_bytes())
    require(record['sha256'] == observed['sha256'], 'different archive')
    mixed, = [row for row in observed['trials'] if len(row['members']) == 2]
    require([m['grid'] for m in mixed['members'].values()] == [[80, 24]]*2 and
            ['hyperlinks' in m['features'] for m in mixed['members'].values()] == [True, False],
            'membership')
    row = record['result']
    before, after = row['before'], row['after']
    require(before['widths'] == after['widths'] == [80, 80] and
            before['generations'] == [1, 1] and after['generations'] == [1, 2], 'replacement')
    links = lambda view: [item['advice']['action']['kind'] for item in view['links']]
    return dict(
        common=before['common'] == 'text' and after['common'] == 'native' and
               before['returns'] == after['returns'] == 'return.ambiguous',
        private=links(before) == ['use', 'fallback'] and links(after) == ['use', 'use'],
        isolated=before['paste'] == after['paste'] == ['set', 'unknown'] and
                 row['previous']['kind'] == 'retired' and row['replacement'].get('reason') == 'unresolved-reply',
        redacted='private-' not in json.dumps(row),
        successor=bytes.fromhex(row['bytes']) == b'\x1b[?2004;1$yNEXT',
        clean=row['count'] == 1 and not row['active'] and not row['timers'] and not row['pending'])


if __name__ == '__main__':
    root = Path(sys.argv[1])
    cli, app, host = ('E77','E78','E79') if sys.argv[2:] == ['--release'] else ('E64','E65','E66')
    data = [json.loads((root / (key + '.json')).read_bytes())
            for key in [cli, app, host, app+'b', app+'c', host+'b']]
    require(len({r['sha256'] for r in data}) == 1, 'different packages')
    print(command(data[0]))
    print(renderer(data[1]))
    print(server(data[2], root / (host+'b.json')))
