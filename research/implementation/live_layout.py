"""M09.4b. Measure the writer independently at both sides of a controlled resize."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import select
import signal
import subprocess
import sys
import termios
import time

node, version, archive, package, output = sys.argv[1:]
source = Path(__file__).resolve()
caller = Path('live_layout.mjs')
display = source.parents[1]/'display'
start = time.monotonic_ns()
ui = subprocess.run([node, caller, 'widget', display], capture_output=True, timeout=30, check=True)
widget = json.loads(ui.stdout)
master, slave = os.openpty()
sizes, wire, moments = [], [], []


def checkpoint(expected):
    if not select.select([child.stderr], [], [], 10)[0]:
        raise TimeoutError(expected)
    actual = child.stderr.readline().strip()
    if actual != expected:
        raise ValueError(actual, expected)
    moments.append(time.monotonic_ns())
    sizes.append(termios.tcgetwinsize(master))
    data = bytearray()
    while select.select([master], [], [], 0)[0]:
        data.extend(os.read(master, 4096))
    wire.append(data.hex())


try:
    termios.tcsetwinsize(master, (6, 20))
    initial = termios.tcgetattr(slave)
    with subprocess.Popen([node, caller, json.dumps(widget['setup']['samples'])],
                          stdout=slave, stdin=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0) as child:
        try:
            checkpoint(b'drawn')
            termios.tcsetwinsize(master, (6, 14))
            os.kill(child.pid, signal.SIGWINCH)
            checkpoint(b'closed')
            _, result = child.communicate(b'next line\n', timeout=10)
        finally:
            if child.poll() is None:
                child.kill()
    unchanged = termios.tcgetattr(slave) == initial
    tail = os.read(master, 4096) if select.select([master], [], [], 0)[0] else b''
finally:
    os.close(master)
    os.close(slave)

record = dict(question='Q09.2', method='M09.4b', utc=datetime.now(timezone.utc).isoformat(),
              python=platform.python_version(), system=platform.platform(), package=package, sha256=archive,
              node=version, recorder=sha256(source.read_bytes()).hexdigest(), caller=sha256(caller.read_bytes()).hexdigest(),
              controls={'display/package-lock.json': sha256((display/'package-lock.json').read_bytes()).hexdigest()},
              exit=child.returncode, diagnostics=ui.stderr.hex(), start=start, moments=moments,
              closed=time.monotonic_ns(), sizes=sizes, wire=wire, tail=tail.hex(), unchanged=unchanged,
              terminal=json.loads(result), widget=widget)
with Path(output).open('x') as out:
    json.dump(record, out, indent=2, ensure_ascii=False)
    out.write('\n')
