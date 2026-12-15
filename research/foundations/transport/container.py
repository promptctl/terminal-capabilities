"""Build a private terminfo entry and expose it to only one of two disposable containers."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SCRIPT = r"""
printf 'term=%s tty=' "$TERM"
if test -t 1; then echo yes; else echo no; fi
infocmp "$TERM" >/dev/null 2>&1; printf 'description=%s\n' "$?"
printf 'colours='; tput colors 2>/dev/null; printf 'exit=%s\n' "$?"
printf 'cursor='; tput cup 2 6 2>/dev/null; printf 'exit=%s\n' "$?"
printf '[\033]8;;https://example.org/study\033\\there\033]8;;\033\\]END\n'
"""


def output(*command):
    return subprocess.check_output(command, text=True, timeout=25).strip()


def collect(image):
    image_id = output("docker", "image", "inspect", image, "--format", "{{.Id}}")
    source = output("infocmp", "-1", "xterm-256color")
    body = "\n".join(line for line in source.splitlines() if line.startswith("\t"))
    description = "study-xterm|synthetic xterm,\n" + body + "\n"
    record = dict(question="Q16.1", method="M16.1", image=image, image_id=image_id,
                  docker=output("docker", "version", "--format", "{{.Server.Version}}"),
                  recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  utc=datetime.now(timezone.utc).isoformat(), tic=output("tic", "-V"),
                  source=description, script=SCRIPT, measurements=[])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        empty = root / "empty"
        empty.mkdir()
        installed = root / "db"
        subprocess.run(["tic", "-o", installed, "-"], input=description, text=True, check=True, timeout=5)
        entry, = installed.rglob("study-xterm")
        record["entry_sha256"] = hashlib.sha256(entry.read_bytes()).hexdigest()
        for directory in (empty, installed):
            cid = root / (directory.name + ".cid")
            start = time.monotonic_ns()
            run = subprocess.run(["docker", "run", "--rm", "--cidfile", cid, "--network", "none",
                                  "--read-only", "-t", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                                  "-v", f"{directory}:/study:ro", "-e", "TERMINFO=/study",
                                  "-e", "TERM=study-xterm", image_id, "sh", "-c", SCRIPT],
                                 capture_output=True, timeout=30)
            elapsed = time.monotonic_ns() - start
            absent = output("docker", "ps", "-aq", "--filter", "id=" + cid.read_text().strip()) == ""
            record["measurements"].append(dict(installed=directory == installed, exit=run.returncode,
                                               output=run.stdout.hex(), stderr_bytes=len(run.stderr),
                                               elapsed_ns=elapsed, removed=absent))
    record["removed"] = not root.exists()
    return record


if __name__ == "__main__":
    print(json.dumps(collect(sys.argv[1]), indent=2))
