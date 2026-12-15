"""Collect the complete pipe, plus a separate report from the installed caller."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def collect(node, role, force):
    env = {"TERM": "xterm-256color"}
    if force:
        env["FORCE_COLOR"] = "3"
    child = subprocess.run([node, "pipe.mjs", role], stdin=subprocess.DEVNULL, capture_output=True,
                           env=env, timeout=10, check=True)
    received = child.stdout
    if role == "pager":
        received = subprocess.run(["less", "-R"], env={"TERM": env["TERM"], "PATH": "/bin:/usr/bin"},
                                  input=child.stdout, capture_output=True, check=True, timeout=5).stdout
    return dict(role=role, env=env, output=child.stdout.hex(), received=received.hex(),
                **json.loads(child.stderr))


if __name__ == "__main__":
    node, version, sha, package, destination = sys.argv[1:]
    trials = [collect(node, role, force) for role, force in
              [('human', False), ('human', True), ('pager', False), ('machine', True)]]
    pager = subprocess.check_output(["less", "--version"], text=True).splitlines()[0]
    with open(destination, "x") as handle:
        json.dump(dict(question="Q04.1", method="M04.3", utc=datetime.now(timezone.utc).isoformat(),
                       node=version, platform=sys.platform, package=package, sha256=sha, pager=pager,
                       recorder_sha256=digest(__file__), child_sha256=digest("pipe.mjs"), trials=trials),
                  handle, indent=2)
        handle.write("\n")
