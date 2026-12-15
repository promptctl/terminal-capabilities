"""M14.2. Measure a foreground consumer with a browser terminal and two independent pipes."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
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
import tty

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from handoff import configured, digest, read_ready

BROWSER = HERE.parents[1] / "display/paste.mjs"
CANDIDATES = b"alpha\nbravo\n"


def supervise(node, case, slave, barrier):
    # [LAW:effects-at-boundaries] The session leader outlives the picker for a pre-reset termios sample.
    fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    original = termios.tcgetattr(slave)
    tty.setraw(slave)
    raw = termios.tcgetattr(slave)
    try:
        with subprocess.Popen([node, "paste.mjs", case], env={"TTY_FD": str(slave)},
                              pass_fds=(slave,), stderr=subprocess.PIPE) as picker:
            foreground = os.tcgetpgrp(slave) == os.getpgid(picker.pid)
            print(picker.pid, flush=True, file=sys.stderr)
            try:
                # [LAW:no-silent-failure] A missed fixture deadline aborts the trial. It gives no mode result.
                _, metadata = picker.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                picker.kill()
                raise
            if picker.returncode:
                raise RuntimeError((picker.returncode, metadata[:500]))
        after = termios.tcgetattr(slave)
        print(json.dumps(dict(foreground=foreground, consumer=json.loads(metadata),
                              unchanged=after == raw)), file=sys.stderr, flush=True)
        if not select.select([barrier], [], [], 5)[0] or os.read(barrier, 1) != b"G":
            raise RuntimeError("missing post-exit observation")
    finally:
        termios.tcsetattr(slave, termios.TCSANOW, original)
    restored = termios.tcgetattr(slave)
    print(json.dumps(dict(local_flags=[s[3] for s in (original, raw, after, restored)],
                          restored=configured(restored) == configured(original))),
          file=sys.stderr)


def line(stream):
    if not select.select([stream], [], [], 6)[0]:
        raise TimeoutError("observer did not answer")
    raw = stream.readline()
    if not raw:
        raise RuntimeError("unexpected observer exit")
    return json.loads(raw)


def observe(browser, **command):
    browser.stdin.write(json.dumps(command).encode() + b"\n")
    browser.stdin.flush()
    return line(browser.stdout)


def send(fd, data):
    if os.write(fd, data) != len(data):
        raise RuntimeError("short stimulus")


@contextmanager
def foreground(node, case, slave, wait):
    # [LAW:effects-at-boundaries] A failed observer must also release its private session and child.
    with subprocess.Popen([sys.executable, "-IB", str(HERE), "supervise", node, case, str(slave), str(wait)],
                          pass_fds=(slave, wait), start_new_session=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as app:
        try:
            yield app
        finally:
            if app.poll() is None:
                os.killpg(app.pid, signal.SIGKILL)


def trial(node, browser, initial, case):
    start = time.monotonic_ns()
    row = dict(case=case, initial=initial)
    master, slave = os.openpty()
    wait, gate = os.pipe()
    try:
        termios.tcsetwinsize(slave, (24, 80))
        setup = b"\x1b[?2004" + (b"h" if initial else b"l")
        row["before"] = observe(browser, start=True, bytes=list(setup))
        with foreground(node, case, slave, wait) as app:
            app.stdin.write(CANDIDATES)
            app.stdin.close()
            pid = line(app.stderr)
            if not select.select([master], [], [], 3)[0]:
                raise TimeoutError("missing query")
            query = read_ready(master, .02)
            row["query"] = query.hex()
            row["answer"] = observe(browser, bytes=list(query))
            send(master, row["answer"]["data"].encode())
            if "write" not in case:
                if not select.select([master], [], [], 2)[0]:
                    raise TimeoutError("missing picker")
                shown = read_ready(master, .02)
                row["shown"] = shown.hex()
                row["during"] = observe(browser, bytes=list(shown), paste="brav")
                if case == "interrupt":
                    os.kill(pid, signal.SIGINT)
                else:
                    send(master, row["during"]["data"].encode() + (b"\x1b" if case == "cancel" else b"\r"))
            row.update(line(app.stderr))
            tail = read_ready(master, .03)
            row["tail"] = tail.hex()
            # [LAW:verifiable-goals] Sample the untouched emulator before another owner can enable paste.
            row["next"] = observe(browser, bytes=list(tail), paste="A\x01B")
            send(gate, b"G")
            if app.wait(timeout=3):
                raise RuntimeError(app.stderr.read()[:900])
            row.update(json.loads(app.stderr.read()))
            row["result_pipe"] = app.stdout.read().hex()
            row["elapsed_ns"] = time.monotonic_ns() - start
            return row
    finally:
        os.close(wait)
        os.close(gate)
        os.close(master)
        os.close(slave)


def capture(node, version, sha, package, path):
    with subprocess.Popen([node, str(BROWSER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as browser:
        info = line(browser.stdout)
        try:
            matrix = [(mode, case) for mode in (False, True) for case in ("accept", "cancel", "interrupt", "write")]
            matrix.extend([(False, "restore"), (False, "write-restore")])
            rows = [trial(node, browser, mode, case) for mode, case in matrix]
        finally:
            browser.stdin.close()
            try:
                if browser.wait(timeout=8):
                    raise RuntimeError("browser observer failed")
            except subprocess.TimeoutExpired:
                browser.kill()
                raise
    record = dict(question="Q14.1", method="M14.2", utc=datetime.now(timezone.utc).isoformat(),
                  system=platform.platform(), node=version, python=platform.python_version(), package=package,
                  sha256=sha, recorder_sha256=digest(HERE), observer_sha256=digest(BROWSER),
                  helper_sha256=digest(HERE.with_name("handoff.py")), child_sha256=digest("paste.mjs"),
                  input_pipe=CANDIDATES.hex(), trials=rows, browser_exit=browser.returncode, **info)
    with open(path, "x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    if sys.argv[1] == "supervise":
        supervise(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    else:
        capture(*sys.argv[1:])
