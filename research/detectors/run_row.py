"""Keep the report off both measured descriptors and use a fresh PTY per writer."""
import json
import os
import pty
import subprocess
import sys
from contextlib import ExitStack

node, script, topology_json = sys.argv[1:]
topology = json.loads(topology_json)
with ExitStack() as stack:
    writers = []
    for name in ("stdout", "stderr"):
        if topology.get(name) == "devnull":
            writers.append(subprocess.DEVNULL)
        else:
            master, slave = pty.openpty()
            stack.callback(os.close, master)
            stack.callback(os.close, slave)
            writers.append(slave)
    report = os.dup(1)
    stack.callback(os.close, report)
    subprocess.run([node, script, "--measure"], stdin=subprocess.DEVNULL,
                   stdout=writers[0], stderr=writers[1], pass_fds=(report,),
                   env={**os.environ, "REPORT_FD": str(report)}, check=True, timeout=10)
