"""Replay paired PTY and display records without SSH, Chromium or the detector."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import statistics
import struct
import sys
import zlib

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
ESC = b'\x1b'
QUERY = ESC + b'[3;7H' + ESC + b'[6n'
CPR = ESC + b'[3;7R'
KEYS = b'z' + ESC + b'[200~NEXT' + ESC + b'[201~'
ORDER = ('prompt','held','prompt','suppressed','prompt','held')
GRID = [80,24]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(name='E162c'):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


def ordered(stamps):
    return all(type(stamp) is int and stamp > 0 for stamp in stamps) and stamps == sorted(stamps)


def chunks(events):
    require(ordered([entry['ns'] for entry in events]), 'reordered byte chunks')
    return b''.join(bytes.fromhex(entry['hex']) for entry in events)


def paeth(left, up, corner):
    mean = left + up - corner
    return min((left,up,corner), key=lambda sample: abs(mean-sample))


def pixel(record):
    """Decode just the recorded four-by-four, eight-bit RGB or RGBA crop."""
    data = b64decode(record['png'],validate=True)
    require(data[:8] == b'\x89PNG\r\n\x1a\n' and sha256(data).hexdigest() == record['sha256'], 'screenshot receipt')
    encoded, header = [], None
    pos = 8
    while pos < len(data):
        count, name = struct.unpack_from('>I4s',data,pos)
        body = data[pos+8:pos+8+count]
        require(len(body) == count, 'screenshot chunk')
        require(zlib.crc32(name + body) == struct.unpack_from('>I',data,pos+8+count)[0], 'screenshot CRC')
        pos += 12+count
        if name == b'IHDR':
            header = struct.unpack('>IIBBBBB',body)
        if name == b'IDAT':
            encoded.append(body)
        if name == b'IEND':
            break
    require(header in ((4,4,8,2,0,0,0),(4,4,8,6,0,0,0)) and pos==len(data), 'screenshot format')
    width,height,_,colour,*_ = header
    stride = 4 if colour == 6 else 3
    raw = zlib.decompress(b''.join(encoded))
    require(len(raw) == height*(width*stride+1), 'screenshot scan lines')
    output = bytearray()
    previous = bytes(width*stride)
    for row in range(height):
        offset = row*(width*stride+1)
        kind = raw[offset]
        require(kind <= 4, 'screenshot filter')
        scan = bytearray()
        for column in range(width*stride):
            left = scan[column-stride] if column>=stride else 0
            up = previous[column]
            corner = previous[column-stride] if column>=stride else 0
            predictor = (0,left,up,(left+up)//2,paeth(left,up,corner))[kind]
            scan.append((raw[offset+column+1]+predictor)&255)
        for column in range(0,len(scan),stride):
            output.extend(scan[column:column+stride])
            if stride == 3:
                output.append(255)
        previous = scan
    require(output.hex() == record['rgba'] and [record['clip'][k] for k in ('width','height')] == [4,4], 'screenshot sample')
    return bytes(output)


def read(data):
    require((data['question'],data['method']) == ('Q06.1','M06.7c') and 'failure' not in data, 'excluded setup or registration')
    require(data['display']['engine'] == '6.0.0' and data['display']['chrome'].startswith('159.') and
        data['teardown'] == dict(errors=[],closed=True), 'display teardown')
    expected_tools = {p.name:sha256(p.read_bytes()).hexdigest() for p in
        [HERE.with_name('remote_pty.py'),HERE.with_name('remote-display.mjs'),ROOT/'display/package-lock.json']}
    require(data['tools'] == expected_tools, 'instrument digest')
    require(data['guest']['network'] == 'host-only' and data['guest']['build'] != data['host']['build'] and
        data['guest']['client'].startswith('OpenSSH_10.6p1') and data['guest']['server'].startswith('OpenSSH_9.9p2'), 'peer provenance')
    cases = []
    ids = set()
    arms = [(path,arm) for arm in ORDER for path in ('direct','ssh-guest')]
    require(len(data['cases']) == len(arms), 'incomplete pairing')
    for row,(path,arm) in zip(data['cases'],arms):
        app = row['application']
        trial = row['trial']
        require(row['arm']==app['arm']==arm and row['path']==path and trial==app['trial'] and trial not in ids and
                row['generation']==app['generation']==1 and app['successor_generation']==2, 'paired trial')
        ids.add(trial)
        require(app['source']==data['tools']['remote_pty.py'] and row['observer']==data['tools'] and
                app['peer']['machine']=='arm64', 'peer instrument')
        require(app['peer'] == data['host'] if path=='direct' else app['peer']['build']==data['guest']['build']
                and 'Python '+app['peer']['python'] == data['guest']['python'], 'peer identity')
        require(app['setup'] == dict(paired=True,foreground=True,raw=True,terminal='xterm-256color',grid=[24,80]),
                'PTY setup')
        restore = app['restore']
        require(restore['changed']==[] and restore['local_flags']==0 and restore['before_size']==restore['after_size'] and
                len(bytes.fromhex(restore['before_size']))==8, 'restored mode and grid')
        require(app['restored'] is True and type(row['exit']) is int and row['exit']==0 and row['stderr_empty'] is True,
                'PTY cleanup')
        def wire(name, expected):
            event = row[name]
            require(chunks(event['read']) == bytes.fromhex(event['hex']) == expected, name+' wire control')
            return event['read'][-1]['ns']
        label = 'READY-'+trial
        frame_ns = wire('frame',(ESC+b'[H'+label.encode()+ESC+b'[2;1H'+ESC+b'[48;2;11;197;113m    '+ESC+b'[0m'))
        query_ns = wire('query',QUERY)
        handoff_ns = wire('handoff',ESC+b'[5;1HHANDOFF-'+trial.encode())
        done_ns = wire('done',ESC+b'[5;1HDONE-'+trial.encode())
        require(row['blank']['grid']==row['paint']['grid']==row['parsed']['grid']==GRID and
            row['blank']['label']=='' and row['paint']['label']==label and
            pixel(row['blank']['pixel']) == bytes([0,0,0,255])*16 and
            pixel(row['paint']['pixel']) == bytes([11,197,113,255])*16 and
            row['blank']['pixel']['clip']==row['paint']['pixel']['clip'], 'first visible frame')
        require(not row['blank']['replies'] and not row['paint']['replies'] and row['parsed']['replies']==[CPR.hex()] and
            row['parsed']['cursor']==[3,7], 'parser origin')
        response = row['release_ns']
        cancellation = row['cancel_send_ns']
        initial = chunks(app['initial'])
        successor = chunks(app['successor'])
        require(chunks(app['start']) == b'g', 'start control')
        require(ordered([row['launch_ns'],frame_ns,row['paint_ns'],row['go_ns'],query_ns,row['parsed_ns'],
                        handoff_ns,row['input']['ns'],done_ns]), 'display clock')
        require(ordered([app['frame_ns'],app['start'][-1]['ns'],app['commit_ns'],
            *(entry['ns'] for entry in app['initial']),app['initial_end_ns'],app['ready_ns'],
            *(entry['ns'] for entry in app['successor']),app['quiet_start_ns'],app['quiet_end_ns']]), 'application clock')
        require(app['quiet_end_ns']-app['quiet_start_ns'] >= 50_000_000 and not app['quiet'], 'quiet tail')
        expected = CPR+KEYS if arm=='held' else KEYS
        require(bytes.fromhex(row['input']['hex']) == successor == expected, 'successor input')
        end = app['initial'][-1]['ns'] if arm=='prompt' and app['initial'] else app['initial_end_ns']
        elapsed = (end-app['commit_ns'])/1e6
        if arm=='prompt':
            require(initial==CPR and ordered([row['parsed_ns'],response,handoff_ns]) and cancellation is None and
                    app['cancel_ns'] is None, 'prompt origin')
        elif arm=='held':
            require(initial==b'c' and ordered([row['parsed_ns'],cancellation,handoff_ns,response]) and
                app['cancel_ns']==app['initial'][-1]['ns'] and response==row['input']['ns'], 'held origin')
        else:
            require(initial==b'' and response is None and cancellation is None and app['cancel_ns'] is None and elapsed>=400,
                    'right-censored response')
        # [LAW:verifiable-goals] The direct peer and recorder share a host monotonic clock.
        # A guest reports its own clock and is paired only through the observed wire.
        if path == 'direct':
            edges = [(app['frame_ns'],row['frame']['read'][0]['ns']), (row['go_ns'],app['start'][0]['ns']),
                     (app['commit_ns'],row['query']['read'][0]['ns']), (app['ready_ns'],row['handoff']['read'][0]['ns']),
                     (row['input']['ns'],app['successor'][0]['ns'])]
            if arm == 'prompt':
                edges.append((response,app['initial'][0]['ns']))
            if arm == 'held':
                edges.append((cancellation,app['cancel_ns']))
            require(all(ordered([send,receive]) for send,receive in edges), 'direct causal edge')
        elif arm == 'prompt':
            # The receiver interval is contained by the round trip, independent of clock offsets.
            host_ns = response-query_ns
            require(end-app['commit_ns'] + max(100_000,host_ns//100) >= host_ns, 'guest interval containment')
        cases.append(dict(trial=trial,path=path,arm=arm,application_ms=elapsed,paint_ms=(row['paint_ns']-frame_ns)/1e6,
            display_ms=None if response is None else (response-query_ns)/1e6))
    return cases


def summary(cases):
    result = {}
    for path in ('direct','ssh-guest'):
        prompt = [row['application_ms'] for row in cases if row['path']==path and row['arm']=='prompt']
        display = [row['display_ms'] for row in cases if row['path']==path and row['arm']=='prompt']
        paint = [row['paint_ms'] for row in cases if row['path']==path]
        result[path] = dict(prompt_ms=prompt,prompt_median_ms=statistics.median(prompt),
            display_prompt_ms=display,first_paint_bound_ms=paint,
            held=sum(row['path']==path and row['arm']=='held' for row in cases),
            right_censored=sum(row['path']==path and row['arm']=='suppressed' for row in cases))
    return result


if __name__ == '__main__':
    print(json.dumps(summary(read(load(sys.argv[1] if len(sys.argv)>1 else 'E162c'))),indent=2))
