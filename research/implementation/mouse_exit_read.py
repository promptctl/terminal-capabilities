"""Compare actual input on both sides of an interrupted tracking change."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(data):
    require(data['question']=='Q17.1' and data['method']=='M17.3b' and not data['errors']
            and data['disconnected'], 'session')
    for tool, key in [('display/mouse-exit.mjs','recorder_sha256'),('foundations/chrome.mjs','harness_sha256'),
                      ('foundations/package-lock.json','lock_sha256')]:
        require(sha256((ROOT/tool).read_bytes()).hexdigest()==data[key], 'instrument')
    modes = [1000,1002,1003,1006,1016]

    def state(*enabled):
        return [f'\x1b[?{n};{1 if n in enabled else 2}$y' for n in modes]

    result = {}
    for trial in data['trials']:
        name = trial['scenario']
        require(trial['interrupted'] and trial['disposed'] and trial['keyboard']==['x'], 'keyboard and cleanup')
        before, active, after = (trial[key] for key in ['before','active','next'])
        require(before['time'] < active['time'] < after['time'] and
                before['grid']==active['grid']==after['grid']==[32,8], 'schedule')
        inherited = name == 'inherited'
        legacy = name == 'tracking'
        sgr = ['\x1b[<0;4;3M','\x1b[<0;4;3m']
        require(before['reports']==(state(1003,1006) if inherited else state())
                and before['click']==(sgr if inherited else []), 'baseline')
        require(active['click']==(['\x1b[M $#','\x1b[M#$#'] if legacy else sgr) and
                active['reports']==(state(1002) if legacy else state(1003 if inherited else 1002,1006)), 'positive')
        acquired = [] if inherited else [1002] if legacy else [1002,1006]
        restore = [] if name == 'omit' else list(reversed(acquired))
        require(trial['sent']==[f'\x1b[?{n}h' for n in acquired]+[f'\x1b[?{n}l' for n in restore], 'changes')
        result[name] = dict(reports=before['reports']==after['reports'],click=before['click']==after['click'])
    require(len(data['trials'])==4 and set(result)=={'tracking','encoding','inherited','omit'}, 'cases')
    require(not result['omit']['click'],'omission control')
    return result


if __name__ == '__main__':
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
