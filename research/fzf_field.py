"""M21.1. Pipe candidates and results through fzf on a private interactive terminal."""
import hashlib
import json
import os
import platform
import re
import select
import shutil
import signal
import stat
import subprocess
import sys
import termios
import time
import tty
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
DISPLAY = HERE.parent / "display"
HELPER = DISPLAY / "fzf.mjs"
ARGS = ["--sync", "--height=10", "--print-query"]
ENV = {"TERM": "xterm-256color", "LANG": "en_US.UTF-8"}
CANDIDATES = b"alpha\nbvolt\nbravo\n"


def send(fd, data):
    if os.write(fd, data) != len(data):
        raise RuntimeError("Short write")


def settings(attrs):
    *fields, chars = attrs
    return [*fields, bytes(c if isinstance(c, int) else c[0] for c in chars).hex()]


def observe(fd):
    start = time.monotonic_ns()
    data = bytearray()
    while (left := 150_000_000 - (time.monotonic_ns() - start)) > 0:
        if select.select([fd], [], [], left / 1e9)[0]:
            block = os.read(fd, 4096)
            if not block or len(data) + len(block) > 65536:
                raise RuntimeError("Closed or excessive successor input")
            data.extend(block)
    return dict(hex=data.hex(), elapsed_ns=time.monotonic_ns() - start)


def owner(fzf):
    """Keep the controlling session alive through the last read, as a shell would."""
    commands, events = os.dup(0), os.dup(1)
    os.login_tty(os.dup(2))

    def report(**event):
        send(events, json.dumps(event).encode() + b"\n")

    def wait_for(command):
        if os.read(commands, 1) != command:
            raise RuntimeError("Unexpected controller command")

    source, writer = os.pipe()
    reader, sink = os.pipe()
    os.dup2(source, 0)
    os.dup2(sink, 1)
    os.close(source)
    os.close(sink)
    send(writer, CANDIDATES)
    os.close(writer)
    report(pipes=[stat.S_ISFIFO(os.fstat(i).st_mode) for i in (0, 1)],
           stderr_tty=os.isatty(2), foreground=os.tcgetpgrp(2) == os.getpgrp(),
           grid=termios.tcgetwinsize(2)[::-1], candidates=CANDIDATES.decode())
    with subprocess.Popen([fzf, *ARGS], env=ENV) as picker:
        os.close(1)
        with os.fdopen(reader, "rb") as result:
            report(stdout=result.read().decode(), status=picker.wait())

    # [LAW:no-ambient-temporal-coupling] Only the controller knows when it has
    # parsed the last PTY output and measured termios before the handoff.
    wait_for(b"R")
    when = termios.TCSANOW
    tty.setraw(2, when)
    report(foreground=os.tcgetpgrp(2) == os.getpgrp(), flush=when == termios.TCSAFLUSH,
           raw=not bool(termios.tcgetattr(2)[3] & (termios.ICANON | termios.ECHO)))
    wait_for(b"P")
    report(**observe(2))
    # Darwin revokes the slave on session leader exit.
    wait_for(b"X")


def run_case(case, fzf, terminal, stack):
    start = time.monotonic_ns()

    def log(kind, **fields):
        case["events"].append(dict(kind=kind, ns=time.monotonic_ns() - start, **fields))

    mode, action = case["mode"], case["action"]
    setup = "\x1b[?2004" + ("l" if mode == "reset" else "h")
    log("entry", write=setup, text="next", **terminal(start=True, write=list(setup.encode()), paste="next"))
    master, slave = os.openpty()
    stack.callback(os.close, master)
    stack.callback(os.close, slave)
    termios.tcsetwinsize(slave, (24, 80))
    before = termios.tcgetattr(slave)
    child = stack.enter_context(subprocess.Popen(
        [sys.executable, "-I", str(HERE), "--owner", fzf],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=slave))

    def abort():
        if child.poll() is None:
            if os.getpgid(child.pid) == child.pid:
                os.killpg(child.pid, signal.SIGKILL)
            else:
                child.kill()
            child.wait(timeout=3)

    stack.callback(abort)

    def receive(kind):
        log(kind, **json.loads(child.stdout.readline()))

    receive("layout")

    def parse():
        data = os.read(master, 8192)
        if not data:
            raise RuntimeError("Closed PTY")
        response = terminal(write=list(data))
        log("output", hex=data.hex(), **response)
        if response["replies"]:
            replies = "".join(response["replies"])
            sent = replies.replace("\x1b[?2004;1$y", "") if mode == "withhold" else replies
            send(master, sent.encode())
            log("reply", sent=sent)
        return response

    def paste(text):
        encoded = terminal(paste=text)["encoded"]
        send(master, encoded.encode())
        log("paste", text=text, encoded=encoded, sent=encoded)

    def input_at(query, count, selected, key):
        while True:
            if master not in select.select([master, child.stdout], [], [], 4)[0]:
                raise RuntimeError(f"Missing fzf screen for {query!r}")
            frame = parse()
            lines = [row["text"] for row in frame["rows"]]
            highlighted = [r["text"] for r in frame["rows"] if r["background"] is not None]
            if (not frame["synchronized"] and ("> " + query).rstrip() in lines
                    and any(f"{count}/3" in line for line in lines)
                    and any(re.fullmatch(rf"[^\s\w]+\s*{selected}", line) for line in highlighted)
                    and (query or all(any(line.endswith(c) for line in lines)
                                      for c in CANDIDATES.decode().splitlines()))):
                break
        if key == "ra":
            paste(key)
        else:
            send(master, key.encode())
            log("key", text=key, sent=key)

    input_at("", 3, "alpha", "b")
    if action == "omit":
        input_at("b", 2, "(bvolt|bravo)", "v")
        input_at("bv", 2, "bvolt", "\r")
    else:
        input_at("b", 2, "(bvolt|bravo)", "ra")
        input_at("bra", 1, "bravo", "v")
        input_at("brav", 1, "bravo", "\x03" if action == "cancel" else "\r")

    while child.stdout not in select.select([master, child.stdout], [], [])[0]:
        parse()
    receive("exit")
    while select.select([master], [], [], 0)[0]:
        parse()
    log("drained", before=settings(before), after=settings(termios.tcgetattr(slave)))
    send(child.stdin.fileno(), b"R")
    receive("ready")
    paste("next")
    send(child.stdin.fileno(), b"P")
    receive("read")
    # Only after the read. TCSANOW entering canonical mode leaves PENDIN on Darwin.
    termios.tcsetattr(slave, termios.TCSAFLUSH, before)
    restored = termios.tcgetattr(slave) == before
    send(child.stdin.fileno(), b"X")
    status = child.wait(timeout=3)
    log("cleanup", owner_exit=status, restored=restored)
    if status or not restored:
        raise RuntimeError("Owner or fixture cleanup failed")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(record):
    fzf = shutil.which("fzf")
    if not fzf:
        raise FileNotFoundError("Missing fzf")
    record.update(fzf=subprocess.check_output([fzf, "--version"], env=ENV, text=True, timeout=5).strip(),
                  fzf_sha256=digest(Path(fzf)), args=ARGS, env=ENV)
    with subprocess.Popen(["node", str(HELPER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as engine:
        def terminal(**command):
            engine.stdin.write(json.dumps(command).encode() + b"\n")
            engine.stdin.flush()
            return json.loads(engine.stdout.readline())

        try:
            record.update(json.loads(engine.stdout.readline()))
            trials = [(mode, action) for mode in ("reset", "set", "withhold")
                      for action in ("accept", "cancel")] + [("set", "omit")]
            for mode, action in trials:
                case = dict(mode=mode, action=action, events=[])
                record["cases"].append(case)
                signal.alarm(12)
                with ExitStack() as stack:
                    run_case(case, fzf, terminal, stack)
        finally:
            signal.alarm(0)
            engine.stdin.close()
            try:
                status = engine.wait(timeout=5)
            except subprocess.TimeoutExpired:
                engine.kill()
                raise
            if status:
                raise RuntimeError("Terminal engine failed")
            record["browser_closed"] = True


def timeout(*_):
    raise TimeoutError("Recorder watchdog expired")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--owner"]:
        owner(sys.argv[2])
    else:
        record = dict(question="Q21.1", method="M21.1", utc=datetime.now(timezone.utc).isoformat(),
                      python=platform.python_version(), system=platform.system(), release=platform.release(),
                      arch=platform.machine(), recorder_sha256=digest(HERE), helper_sha256=digest(HELPER),
                      lock_sha256=digest(DISPLAY / "package-lock.json"), cases=[])
        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(20)
        try:
            collect(record)
        except BaseException as error:
            record["failure"] = type(error).__name__
            raise
        finally:
            print(json.dumps(record, indent=2))
