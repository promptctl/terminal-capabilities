"""Offline M17.7 checks for Pointer events at the editor target."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing_read import inspect, load, require, report, same_json
from mouse_read import read as matrix
from mouse_exit_read import read as exits

def read(record, name='E156c'):
    cases = inspect(record, name, 'D8.5.md', 'gestures', '0.48.0', 'Q17.1', 'M17.7', sources=["evidence/E62d.json","evidence/E62f.json"])
    controls = matrix(load('E62d'))['cases']
    exit_record = load('E62f')
    require(not exits(exit_record)['omit']['click'], 'omission control')
    require(len(cases['comparisons']) == 11 and len(cases['transitions']) == 3, 'matrix')
    checks = {}
    for ref in controls:
        mode = ref['tracking_mode']
        if not mode:
            require(not ref['events']['press-release'], 'reset control')
            continue
        name = ref['route']+'/'+ref['id']
        row, = [r for r in cases['comparisons'] if (r['path'],r['id']) == (ref['route'],ref['id'])]
        pixel = ref['units'] == 'css-pixels'
        request = dict(mode=mode,encoding=ref['encoding'],coordinates='pixel' if pixel else 'cell')
        for stage, point in [('before',(4,4)), ('after',(8,7))]:
            checks[name+stage] = row[stage] == dict(accepted='bravo',request=request,
                                                   cell=dict(column=point[0],row=point[1]))
        checks[name+' gestures'] = row['choices'] == ['track','track',
            'track' if ref['events']['drag-move'] else 'keyboard',
            'track' if ref['events']['motion'] else 'keyboard','track']
        ctrl = ref['events']['control-click']
        modified = 'track' if len(ctrl)==2 and all('control' in r['modifiers'] for r in ctrl) else 'keyboard'
        checks[name+' controls'] = row['interventions'] == dict(reserved='keyboard',lost='keyboard',
            denied='skip',keyboard='blocked',modified=modified,control=['control']) and row['keys']==['cancel']
        checks[name+' scale'] = row['stale']=='keyboard' and row['unscaled']==('keyboard' if pixel else 'track')
    for observed, prior in [('owned','encoding'),('inherited','inherited'),('omitted','omit')]:
        row, = [r for r in cases['transitions'] if r['name']==observed]
        ref, = [r for r in exit_record['trials'] if r['scenario']==prior]
        require(row['disposed'] and row['active']==ref['active']['click'] and row['keyboard']==['x'], 'widget')
        checks[observed] = (row['baseline']==ref['before']['click'] and row['sent']==ref['sent']
            and row['next']==ref['next']['click'] and row['decision']==('preserve' if prior=='inherited' else 'track'))
    return checks

if __name__ == '__main__':
    require(all(read(load('E156b'), 'E156b').values()), 'first review')
    report(read(load('E156c')))
