"""M23.2 and M24.1. Native host on the outer PTY, unmodified Ink on the inner one."""
import argparse
import json
import os
import platform
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from native import CONFIG, digest, emit, window

APP = HERE.parent / "ink"
QUERY = b"\x1b[?u"
FLAGS = re.compile(rb"\x1b\[\?[0-9]+u")


def flags():
    # [LAW:effects-at-boundaries] These controls terminate here, outside the application.
    start = time.monotonic_ns()
    emit(QUERY)
    chunks = window(start, 100_000_000)
    answer = b"".join(bytes.fromhex(data) for _, data in chunks)
    if not FLAGS.fullmatch(answer):
        raise RuntimeError("Unexpected or missing native flags control")
    return answer


def trial(node, root, condition, row):
    report = root / condition
    mode = "disabled" if condition == "disabled" else "auto"
    master, slave = os.openpty()
    start = time.monotonic_ns()
    events = row["events"] = []

    def log(action, data):
        events.append([time.monotonic_ns() - start, action, data.hex()])

    def send(kind, data):
        if os.write(master, data) != len(data):
            raise RuntimeError("Short delivery to Ink")
        log(kind, data)

    def drain(stop):
        while (left := stop - time.monotonic_ns()) > 0:
            if not select.select([master], [], [], left / 1e9)[0]:
                break
            route()

    stream = bytearray()

    def route():
        chunk = os.read(master, 8192)
        if not chunk or len(stream) + len(chunk) > 32768:
            raise RuntimeError("Truncated or excessive application output")
        stream.extend(chunk)
        log("output", chunk)
        emit(chunk)

    try:
        termios.tcsetwinsize(slave, (24, 80))
        initial = termios.tcgetattr(slave)
        contrast = condition in ("echo", "quiet")
        if contrast:
            chosen = initial.copy()
            chosen[3] = (chosen[3] | termios.ECHO if condition == "echo"
                         else chosen[3] & ~termios.ECHO)
            termios.tcsetattr(slave, termios.TCSANOW, chosen)
            row["echo_mask"] = termios.ECHO
            row["lflags"] = [termios.tcgetattr(slave)[3]]
        log("entry", flags())
        env = {key: os.environ[key] for key in ("TERM", "TERM_PROGRAM", "TERM_PROGRAM_VERSION")}
        command = [node, APP / "app.mjs", mode, report]
        with subprocess.Popen(command, env=env, stdin=slave, stdout=slave, stderr=subprocess.PIPE,
                              start_new_session=True) as child:
            try:
                deadline = start + 4_000_000_000
                answer = bytearray()
                released = False
                while True:
                    # [LAW:no-ambient-temporal-coupling] Gate the intervention on actual bytes.
                    if b"Pick x" in stream and b"\033[?2026l" in stream and (
                            condition == "disabled" or FLAGS.fullmatch(answer)):
                        break
                    left = deadline - time.monotonic_ns()
                    if left <= 0 or child.poll() is not None:
                        raise RuntimeError("Missing first frame or native response")
                    ready = select.select([master, 0], [], [], min(left / 1e9, 0.1))[0]
                    if master in ready:
                        route()
                    if 0 in ready:
                        answer.extend(os.read(0, 256))
                        if len(answer) > 64:
                            raise RuntimeError("Unexpected terminal input")
                        if FLAGS.fullmatch(answer):
                            log("response", answer)
                            if condition != "held":
                                if contrast:
                                    row["lflags"].append(termios.tcgetattr(slave)[3])
                                send("release", answer)
                                if contrast:
                                    row["lflags"].append(termios.tcgetattr(slave)[3])
                                released = True
                if condition == "held":
                    drain(time.monotonic_ns() + 320_000_000)
                    send("release", answer)
                elif condition != "disabled" and not released:
                    raise RuntimeError("No prompt delivery")
                drain(time.monotonic_ns() + 250_000_000)
                log("active", flags())
                send("key", b"x")
                while child.poll() is None:
                    if time.monotonic_ns() > deadline:
                        raise TimeoutError("Ink did not exit")
                    drain(time.monotonic_ns() + 20_000_000)
                # The parent keeps the slave open, so read all remaining writes after process exit.
                while select.select([master], [], [], 0)[0]:
                    route()
                row["exit"] = child.returncode
                # [LAW:behavior-not-structure] A pipe may receive terminal cleanup commands.
                err = child.stderr.read()
                if not re.fullmatch(rb"(?:\x1b\[\?25h)*", err):
                    row["unclassified_stderr_bytes"] = len(err)
                    raise RuntimeError("Unclassified application stderr")
                row["stderr_hex"] = err.hex()
                if child.returncode:
                    raise RuntimeError("Application error")
                row["app"] = json.loads(report.read_bytes())
                log("after", flags())
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=2)
                after = termios.tcgetattr(slave)
                row["changed"] = [i for i, (a, b) in enumerate(zip(initial, after)) if a != b]
                row["lflag_delta"] = initial[3] ^ after[3]
                termios.tcflush(slave, termios.TCIOFLUSH)
                termios.tcsetattr(slave, termios.TCSANOW, initial)
                row["restored"] = termios.tcgetattr(slave) == initial
    finally:
        os.close(master)
        os.close(slave)


def observe(node, output, study):
    record = dict(grid=list(os.get_terminal_size(0)), term=os.environ["TERM"],
                  host=os.environ["TERM_PROGRAM"], version=os.environ["TERM_PROGRAM_VERSION"], cases={})
    before = termios.tcgetattr(0)
    try:
        if os.ttyname(0) != os.ttyname(1) or os.tcgetpgrp(0) != os.getpgrp():
            raise RuntimeError("Expected paired foreground PTY")
        tty.setraw(0, termios.TCSANOW)
        conditions = ("echo", "quiet") if study == "echo" else ("disabled", "prompt", "held")
        for condition in conditions:
            row = record["cases"][condition] = {}
            trial(node, output.parent, condition, row)
    except BaseException as error:
        record["failure"] = type(error).__name__
        raise
    finally:
        termios.tcsetattr(0, termios.TCSAFLUSH, before)
        record["restored"] = termios.tcgetattr(0) == before
        output.write_text(json.dumps(record))


def main(app, study):
    gui = app / "Contents/MacOS/wezterm-gui"
    node = Path(shutil.which("node")).resolve(strict=True)
    question, method = ("Q24.1", "M24.1") if study == "echo" else ("Q23.1", "M23.2")
    record = dict(question=question, method=method, utc=datetime.now(timezone.utc).isoformat(),
                  recorder_sha256=digest(HERE), shared_sha256=digest(HERE.with_name("native.py")),
                  gui_sha256=digest(gui), config=CONFIG, system=platform.system(),
                  arch=platform.machine(), python=platform.python_version(), os_release=platform.mac_ver()[0],
                  node=subprocess.check_output([node, "-v"], text=True).strip(),
                  versions={pkg: json.loads((APP / "node_modules" / pkg / "package.json").read_bytes())["version"]
                            for pkg in ("ink", "react")},
                  inputs={name: digest(APP / name) for name in ("app.mjs", "package.json", "package-lock.json")})
    try:
        # Use a short private directory so the GUI has room for its own UNIX socket.
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp).resolve()
            config, output = root / "fixture.lua", root / "result.json"
            config.write_text(CONFIG)
            env = dict(HOME=str(root), PATH=os.environ["PATH"], XDG_CONFIG_HOME=str(root),
                       XDG_CACHE_HOME=str(root), XDG_RUNTIME_DIR=str(root))
            command = [gui, "--config-file", config, "start", "--always-new-process", "--no-auto-connect",
                       "--cwd", root, "--", sys.executable, "-I", HERE, "--child", node, output, study]
            try:
                host = subprocess.run(command, env=env, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, timeout=20)
                record["host_exit"] = host.returncode
                host.check_returncode()
            finally:
                if output.is_file():
                    record["child"] = json.loads(output.read_bytes())
            if "child" not in record or "failure" in record["child"]:
                raise RuntimeError("Incomplete Ink observation")
    except BaseException as error:
        record["failure"] = type(error).__name__
        raise
    finally:
        print(json.dumps(record, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        observe(sys.argv[2], Path(sys.argv[3]), sys.argv[4])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("app", type=Path)
        parser.add_argument("--echo", action="store_true", help="run the M24.1 echo contrast")
        options = parser.parse_args()
        main(options.app.resolve(), "echo" if options.echo else "delivery")
