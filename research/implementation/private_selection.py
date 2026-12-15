"""M11.3. Only synthetic, memory-local clipboard data. Retain outcome classes and equality."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import platform
import secrets
import time

MIME = b64encode(b'text/plain')
LIMIT = 16


def requests(protocol, operation, target, sample):
    encoded = b64encode(sample)
    if protocol == 52:
        return [b'52;' + (b'p' if target == 'primary' else b'c') + b';' +
                (encoded if operation == 'write' else b'?')]
    location = b':loc=primary' if target == 'primary' else b''
    if operation == 'read':
        return [b'5522;type=read' + location + b';' + MIME]
    return [b'5522;type=write' + location, b'5522;type=wdata:mime=' + MIME + b';' + encoded, b'5522;type=wdata']


def handle(frames, store, permissions):
    # The isolated host operates on already delimited OSC bodies.
    if frames[0].startswith(b'52;'):
        _, sel, data = frames[0].split(b';')
        key = {b'p':'primary', b'c':'clipboard'}[sel]
        if data == b'?':
            value = store.get(key,b'') if permissions['read'] else b''
            return [b'52;' + sel + b';' + b64encode(value)]
        sample = b64decode(data, validate=True)
        if key in store and permissions['write'] and len(sample) <= LIMIT:
            store[key] = sample
        return []

    key = 'primary' if b'loc=primary' in frames[0] else 'clipboard'
    command = 'read' if frames[0].startswith(b'5522;type=read') else 'write'
    prefix = b'5522;type=' + command.encode() + b':status='
    if key not in store:
        return [prefix+b'ENOSYS']
    if not permissions[command]:
        return [prefix+b'EPERM']
    if command == 'read':
        if frames[0].split(b';')[-1] != MIME:
            raise ValueError('unexpected MIME')
        return [prefix+b'OK',prefix+b'DATA:mime='+MIME+b';'+b64encode(store[key]),prefix+b'DONE']
    if frames[-1] != b'5522;type=wdata':
        raise ValueError('unterminated transfer')
    data = b64decode(frames[1].split(b';')[-1],validate=True)
    if len(data) > LIMIT:
        return [prefix+b'EFBIG']
    store[key] = data
    return [prefix+b'DONE']


def trial(protocol, target, operation, condition):
    seed = b'' if condition == 'empty' else secrets.token_bytes(8)
    sample = secrets.token_bytes(LIMIT + int(condition == 'over'))
    permissions = {'read':condition not in ('deny-read','zellij-primary'),
                   'write':condition != 'deny-write'}
    store = {'clipboard':seed,'primary':seed}
    if condition == 'unavailable':
        del store[target]
    route = 'missing' if condition == 'unpaired' else 'paired'
    frames = requests(protocol,operation,target,sample)
    start = time.monotonic_ns()
    attempted = route == 'paired' or operation == 'write'
    replies = handle(frames,store,permissions) if attempted and condition != 'filter' else []
    ordinary = [b'k',b'52;s;?',b'\x1b[1;2R']
    queue = [ordinary[0], *([] if condition == 'withhold' else replies), *ordinary[1:]]
    active = attempted and condition != 'cancel'
    consumed, passthrough, late = [], [], 0
    expected = b'52;' + (b'c' if target == 'clipboard' else b'p') + b';' if protocol == 52 else (
        b'5522;type='+operation.encode()+b':status=')
    for body in queue:
        if not body.startswith(expected):
            passthrough.append(body)
        elif active:
            consumed.append(body[len(expected):])
        else:
            late += 1
    active = False
    statuses = []
    for message in consumed:
        if protocol == 52 or message.startswith(b'DATA:'):
            data = b64decode(message.split(b';')[-1],validate=True)
            statuses.append('empty' if not data else 'seed' if data == seed else 'other')
        else:
            statuses.append(message.decode())
    changed = store.get(target) == sample
    other = store['clipboard' if target == 'primary' else 'primary'] == seed
    store.clear()
    return dict(protocol=protocol,target=target,operation=operation,condition=condition,permissions=permissions,
                payload=len(sample) if operation == 'write' else None, route=route, attempted=attempted,
                generated=len(replies), statuses=statuses, late=late, changed=changed, other_unchanged=other,
                forwarded=passthrough == ordinary, listeners=int(active), cleared=not store, ns=time.monotonic_ns()-start)


if __name__ == '__main__':
    trials = []
    for protocol in (52,5522):
        for target in ('clipboard','primary'):
            for operation in ('write','read'):
                conditions = ['allow','deny-read','deny-write','unavailable','filter','withhold']
                conditions += ['empty','cancel','unpaired'] if operation == 'read' else ['over']
                if target == 'primary' and protocol == 52:
                    conditions.append('zellij-primary')
                trials.extend(trial(protocol,target,operation,condition) for condition in conditions)
    print(json.dumps(dict(question='Q11.1',method='M11.3',utc=time.strftime('%FT%TZ',time.gmtime()),
                 recorder=sha256(Path(__file__).read_bytes()).hexdigest(),python=platform.python_version(),
                 limit=LIMIT,trials=trials),indent=2))
