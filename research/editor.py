"""M25.1. Resume a real ZLE editor after replaying fzf's terminal writes."""
import hashlib
import json
import os
import platform
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
HELPER = HERE.parent / "display/fzf.mjs"
INPUT = b"A\x01B"
PROMPT = b"edit> "
ENABLE = b"\x1b[?2004h"
SCRIPT = '''bindkey -e
value=''
vared -p 'edit> ' value || exit 1
print -rn -- "$value"
'''


def owner(zsh):
    # Keep the private controlling session alive until the parent verifies cleanup.
    commands, results = os.dup(0), os.dup(1)
    os.login_tty(os.dup(2))
    env = dict(HOME=os.getcwd(), ZDOTDIR=os.getcwd(), TERM="xterm-256color", LANG="en_US.UTF-8")
    proc = subprocess.run([zsh, "-dfc", SCRIPT], stdout=subprocess.PIPE, env=env, timeout=6)
    event = dict(exit=proc.returncode, value=proc.stdout.hex(),
                 foreground=os.tcgetpgrp(2) == os.getpgrp())
    os.write(results, json.dumps(event).encode() + b"\n")
    if os.read(commands, 1) != b"X":
        raise RuntimeError("Missing cleanup acknowledgment")


def observe(previous, suppress, engine, row, stack, zsh):
    start = time.monotonic_ns()

    def log(kind, data):
        row["events"].append([time.monotonic_ns() - start, kind, data.hex()])

    def received(data, **options):
        answer = engine(write=list(data), **options)
        if answer["replies"]:
            raise RuntimeError("Unexpected terminal response to editor")
        return answer

    def paste(text):
        return engine(paste=text.decode())["encoded"].encode()

    history = previous["events"]
    output = b"".join(bytes.fromhex(e["hex"]) for e in history if e["kind"] == "output")
    state = engine(start=True, write=list(ENABLE + output))
    row["prior_replies"] = state["replies"]
    log("prior", paste(b"next"))
    master, slave = os.openpty()
    stack.callback(os.close, master)
    stack.callback(os.close, slave)
    termios.tcsetwinsize(slave, (24, 80))
    initial = termios.tcgetattr(slave)
    home = stack.enter_context(tempfile.TemporaryDirectory())
    proc = stack.enter_context(subprocess.Popen(
        [sys.executable, "-I", HERE, "--owner", zsh], cwd=home,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=slave))

    def abort():
        if proc.poll() is None:
            if os.getpgid(proc.pid) == proc.pid:
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait(timeout=3)

    stack.callback(abort)

    def read():
        block = os.read(master, 8192)
        if not block or time.monotonic_ns() - start > 5_000_000_000:
            raise RuntimeError("Incomplete editor capture")
        return block

    # [LAW:no-ambient-temporal-coupling] ZLE can send the enable after the prompt.
    startup = bytearray()
    while PROMPT not in startup or ENABLE not in startup:
        if master not in select.select([master, proc.stdout], [], [], 4)[0]:
            raise RuntimeError("Missing prompt")
        startup.extend(read())
    log("editor", startup)
    sent = startup.replace(ENABLE, b"") if suppress else startup
    frame = received(sent)
    log("sent", sent)
    row["prompt_rows"] = [r["text"] for r in frame["rows"]]
    data = paste(INPUT) + b"\r"
    if os.write(master, data) != len(data):
        raise RuntimeError("Short paste")
    log("input", data)
    while proc.stdout not in select.select([master, proc.stdout], [], [], 4)[0]:
        if not select.select([master], [], [], 0)[0]:
            raise RuntimeError("Editor did not finish")
        block = read()
        received(block)
        log("output", block)
    row.update(json.loads(proc.stdout.readline()))
    while select.select([master], [], [], 0)[0]:
        block = read()
        received(block)
        log("output", block)
    log("after", paste(b"next"))
    row["lflag_delta"] = initial[3] ^ termios.tcgetattr(slave)[3]
    termios.tcsetattr(slave, termios.TCSAFLUSH, initial)
    row["restored"] = termios.tcgetattr(slave) == initial
    proc.stdin.write(b"X")
    proc.stdin.flush()
    row["owner_exit"] = proc.wait(timeout=3)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(source, record):
    zsh = Path(shutil.which("zsh")).resolve(strict=True)
    record.update(source_sha256=digest(source), helper_sha256=digest(HELPER),
                  lock_sha256=digest(HELPER.with_name("package-lock.json")),
                  zsh_sha256=digest(zsh), zsh=subprocess.check_output([zsh, "--version"], text=True).strip())
    with subprocess.Popen(["node", HELPER], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as browser:
        def engine(**cmd):
            browser.stdin.write(json.dumps(cmd).encode() + b"\n")
            browser.stdin.flush()
            return json.loads(browser.stdout.readline())

        try:
            record.update(json.loads(browser.stdout.readline()))
            for previous in json.loads(source.read_bytes())["cases"]:
                if previous["mode"] == "reset" or previous["action"] == "omit":
                    continue
                for suppress in (False, True):
                    row = dict(mode=previous["mode"], action=previous["action"], suppress=suppress, events=[])
                    record["cases"].append(row)
                    with ExitStack() as stack:
                        observe(previous, suppress, engine, row, stack, zsh)
        finally:
            browser.stdin.close()
            try:
                record["browser_exit"] = browser.wait(timeout=5)
            except subprocess.TimeoutExpired:
                browser.kill()
                raise


if __name__ == "__main__":
    if sys.argv[1] == "--owner":
        owner(sys.argv[2])
    else:
        record = dict(question="Q25.1", method="M25.1", utc=datetime.now(timezone.utc).isoformat(),
                      python=platform.python_version(), system=platform.system(), release=platform.release(),
                      arch=platform.machine(), recorder_sha256=digest(HERE), cases=[])
        try:
            collect(Path(sys.argv[1]), record)
        except BaseException as error:
            record["failure"] = type(error).__name__
            raise
        finally:
            print(json.dumps(record, indent=2))
