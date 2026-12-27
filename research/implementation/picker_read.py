"""Offline M17.6 checks for Picker ownership and the next accepted line."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import installed, HERE, ROOT, digest, load, require, report, same_json
from interaction_read import events
from paste_read import read as paste

def read(record):
    controls = installed(record, 'Q17.1', 'M17.6', 'picker', ["evidence/E63.json","display/package-lock.json"],
                      '0.47.0', 'D8.4.md')
    cases = record['cases']
    source, _ = controls
    require(all(x['focus'] and x['framing'] and x['suppression'] for x in events(source)), 'E63')
    raw = cases['raw']
    require(raw['sha256'] == record['sha256'] and raw['child_sha256'] == record['caller']
            and raw['recorder_sha256'] == digest(HERE/'paste.py')
            and raw['helper_sha256'] == digest(HERE/'handoff.py')
            and raw['observer_sha256'] == digest(ROOT/'display/paste.mjs')
            and record['editor'] == digest(ROOT/'editor.py')
            and record['observer'] == digest(ROOT/'display/fzf.mjs'), 'instruments')
    require(record['zsh'].startswith('zsh 5.9') and raw['engine'] == record['browser']['engine'] == '6.0.0'
            and raw['chrome'] == record['browser']['chrome'] == '159.0.8154.113', 'builds')
    checks = {}
    for r, result in zip(raw['trials'], paste(raw), strict=True):
        app, case = r['consumer'], r['case']
        fail = 'restore' in case
        expected = ['paste-start','paste-end'] if app['result'] in ['accept','cancel'] else []
        checks[case+str(r['initial'])] = (result['flags_same'] and result['output_matches']
            and result['mode_same'] is not fail
            and r['next']['data'] == ('\x1b[200~A\x01B\x1b[201~' if fail or r['initial'] else 'A\x01B')
            and app['binding'] == 1 and app['outstanding'] == ([2004] if fail else [])
            and app['events'] == expected)
    require(len(cases['edits']) == 6, 'ZLE matrix')
    for case in ['cancel','interrupt','restore']:
        source_row, = [r for r in raw['trials'] if r['case'] == case and not r['initial']]
        stream = '1b5b3f323030346c' + source_row['query'] + source_row['shown'] + source_row['tail']
        for suppress in [False,True]:
            edit, = [e for e in cases['edits'] if e['case']==case and e['suppress'] is suppress]
            require(edit['restored'] and edit['foreground'] and edit['exit']==edit['owner_exit']==0
                    and edit['stream'] == stream, 'ZLE control')
            startup, = [bytes.fromhex(b) for _,name,b in edit['events'] if name=='editor']
            forwarded, = [bytes.fromhex(b) for _,name,b in edit['events'] if name=='sent']
            enable = b'\x1b[?2004h'
            require(enable in startup and forwarded == (startup.replace(enable,b'') if suppress else startup),
                    'editor writes')
            prior, = [bytes.fromhex(b) for _,name,b in edit['events'] if name=='prior']
            which = (not suppress or case=='restore')
            sent, = [bytes.fromhex(b) for _,name,b in edit['events'] if name=='input']
            frame = lambda b: b'\x1b[200~'+b+b'\x1b[201~'
            checks['editor/'+case+str(suppress)] = (
                prior == (frame(b'next') if case=='restore' else b'next')
                and sent == (frame(b'A\x01B') if which else b'A\x01B')+b'\r'
                and edit['value'] == ('410142' if which else '4241'))
    original = next(s for s in source['runs'][0]['result']['log'] if s['phase']=='events')
    for stream, row in zip(['forwarded','suppressed'],cases['focus'],strict=True):
        focus = ['focus-gained','focus-lost']
        boundaries = ['paste-start','paste-end']
        delivered = focus+boundaries if stream=='forwarded' else boundaries
        checks[stream] = (row['raw']==original[stream] and row['accepted']=='reset' and not row['restore']
                          and row['events']==delivered and row['delivery']=={
                              key:'observed' if key in delivered else 'filtered' for key in focus+boundaries})
    return checks

if __name__ == '__main__':
    require(all(read(load('E155b')).values()), 'first reviewed trial')
    report(read(load('E155c')))
