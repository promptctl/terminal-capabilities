"""Offline M30.6 checks for One connection across input, repaint and replacement."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import inspect, load, require, report, same_json

def read(record, name='E157b'):
    cases = inspect(record, name, 'D8.6.md', 'connection', '0.49.0', 'Q30.1', 'M30.6', sources=["evidence/E151.json","evidence/E65.json","evidence/E65b.json"], helpers=['../../examples/renderer.mjs'])
    prior = load('E151')['result']['cases']
    require([(prior['host/'+k]['action']['kind'], prior['host/'+k]['next']['region'])
             for k in ['direct','filtered','stale']] == [('partial',[0,5]),('append',[0,5]),('partial',[1,4])],
            'formatter control')
    prompt, = [r for r in load('E65')['result'] if r['trial'] == 'prompt']
    late, = [r for r in load('E65b')['trials'] if r['late']]
    f, node, host = cases['fixture'], cases['node'], cases['embedded']
    app = node['app']
    esc = '\x1b['
    modes = [1000,1002,1003,1006,1016]
    def replies(active):
        return [esc+'?%d;%d$y' % (m, 1 if m in active else 2) for m in modes]
    require(f['lookalike'] == prompt['bytes'] and prompt['count'] == 1 and
            bytes.fromhex(f['lookalike']) == b'x\x1b[200~a\x1b[?2004;1$yb\x1b[201~y' and
            bytes.fromhex(f['successor']) == bytes.fromhex(late['successor']) == b'\x1b[4;1RNEXT\n', 'reader controls')
    require(f['reset'] == esc+'?2004;2$y' and f['late'] == esc+'?1004;2$y' and f['flags'] == esc+'?0u' and
            f['entry'] == f['restored'] == replies([]) and f['active'] == replies([1000,1006]) and
            f['click'] == [esc+'<0;4;3M',esc+'<0;4;3m'] and f['key'] == 'j' and f['next'] == 'NEXT\r', 'widget controls')
    require(node['foreground'] is True and node['exit'] == 0 and app['terminal'] is True and
            same_json(app['pipes'],[False,False]) and same_json(node['mode'],dict(canonical=False,echo=False,
            signals=False,vmin=1,vtime=0)) and host['disposed'] and cases['after']['disposed'], 'launch and disposal')
    clocks, wire = zip(*app['wire'])
    observed = cases['observed']
    require(list(wire) == [r['bytes'] for r in observed] and clocks[0] > 0 and
            all(a < b for a,b in zip(clocks,clocks[1:])), 'wire replay')
    checks = {}
    checks['first'] = app['before'] == 0 and app['frame'] == [1,'append','neutral'] and observed[0]['dom'][0] == 'READY'
    checks['wire'] = list(wire) == ['READY',esc+'?2004$p',esc+'?u',esc+'?2004h',esc+'?1000h',esc+'?1006h',
                                   esc+'?1006l',esc+'?1000l','\r\nbravo',esc+'?2004l',esc+'?1004$p']
    checks['pair'] = (app['refusal']['reason'] == 'input.unpaired' and app['machine']['cause'] == 'sink.machine'
                      and app['reader']['binding'] == dict(kind='use', index=0, mode='inherited'))
    checks['query'] = (app['shared'] == ['cancelled','reply'] and app['modes'] == [['unknown',None],['available','reset']]
                       and observed[1]['reply'] == f['reset'] and app['keyboard']['kind'] == 'flags' and app['keyboard']['flags'] == 0)
    checks['grid'] = (node['grid'] == [app['grid']['rows'], app['grid']['columns']] == [8,32] and
                      app['widths'] == [16,32,None,32])
    checks['input'] = (bytes(app['keys']) == bytes.fromhex(f['lookalike']) + ('j'+''.join(f['click'])+f['late']).encode()
                       and app['events'] == ['paste-start','paste-end'])
    checks['selection'] = (app['selected'] == ['bravo','bravo'] and app['mouse'] == 'track' and
                           observed[-1]['dom'][:2] == ['READY','bravo'])
    checks['data'] = node['data'] == '{"selected":"bravo"}\n'
    checks['replacement'] = (app['applied'] is False and app['late'] == f['late'] and
                             app['resumed'] == [2,'unknown','unknown','formatter.strip'])
    checks['release'] = (app['counts'] == [[1,0],[1,0],[1,0],[0,0]] and not app['outstanding'] and
                         node['unchanged'] is True and host['borrowed'] is True)
    checks['successor'] = (cases['after']['mouse'] == f['entry'] and cases['after']['paste'] == f['reset'] and
                           cases['after']['next'] == app['line'] == f['next'])
    direct, filtered = host['frames']
    checks['redraw'] = (direct['action'] == 'partial' and direct['wire'][0]['region'] == [1,4] and
                        direct['wire'][-1]['region'] == filtered['wire'][-1]['region'] == [0,5] and
                        filtered['action'] == 'append' and len(filtered['wire']) == 1 and
                        all(r['after']['region'] == [0,5] and any('NEXT' in line for line in r['after']['dom'])
                            for r in host['frames']))
    checks['scope'] = (host['provider'] == 'c' and host['paste'] == 'reset' and host['updates'] == [
        ['first','action','partial'],['first','grid',[16,6]],['first','provider','a'],['first','os','light'],
        ['first','defaults','unknown'],['first','paste',None],['mode','paste','reset'],
        ['provider','provider','b'],['appearance','os','dark'],['filter','action','append']])
    return checks

if __name__ == '__main__':
    require(all(read(load('E157'), 'E157').values()), 'original comparison')
    report(read(load('E157b')))
