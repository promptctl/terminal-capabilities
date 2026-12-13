"""M02.1. Collect output on disposable PTYs, with no terminal answering discovery."""
import errno
import fcntl
import hashlib
import json
import os
import platform
import pty
import select
import signal
import subprocess
import sys
import tempfile
import termios
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
STIMULUS = (b"P\033[4mU\033[0m\033[4:3mC\033[0m["
            b"\033]8;;https://example.org\007there\033]8;;\007]END")
FEATURES = ["", "hyperlinks", "usstyle", "hyperlinks,usstyle"]


def emit():
    # [LAW:no-ambient-temporal-coupling] Hold the frame until its receiver acknowledges END.
    signal.alarm(8)
    if os.get_terminal_size() != (80, 24):
        raise RuntimeError("Unexpected grid")
    if os.write(1, STIMULUS) != len(STIMULUS):
        raise RuntimeError("Incomplete exchange")
    while not Path(sys.argv[2], "painted").exists():
        time.sleep(0.01)
    Path(sys.argv[2], "complete").write_text(os.environ["TERM"])


def frame(directory, command):
    env = dict(PATH=os.environ["PATH"], TERM="xterm-256color",
               HOME=str(directory), SCREENDIR=str(directory))

    def take_control():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    fd, slave = pty.openpty()
    output = bytearray()
    start = time.monotonic()
    try:
        termios.tcsetwinsize(slave, (24, 80))
        process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave,
                                   cwd=directory, env=env, preexec_fn=take_control)
    except BaseException:
        os.close(fd)
        raise
    finally:
        os.close(slave)
    try:
        while b"]END" not in output:
            remaining = 6 - (time.monotonic() - start)
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise TimeoutError("No frame boundary")
            block = os.read(fd, 4096)
            if not block or len(output) + len(block) > 65536:
                raise RuntimeError("Truncated or excessive output")
            output.extend(block)
        end = output.index(b"]END") + 4
        elapsed = time.monotonic() - start
        (directory / "painted").touch()
        # Screen drains the PTY before exiting. Teardown is outside the frame.
        while process.poll() is None and time.monotonic() - start < 10:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    if not os.read(fd, 4096):
                        break
                except OSError as error:
                    if error.errno != errno.EIO:
                        raise
                    break
        status = process.wait(timeout=2)
    finally:
        os.close(fd)
        if process.poll() is None:
            process.kill()
            process.wait()
    if status != 0:
        raise RuntimeError(f"Client exited with status {status}")
    term = (directory / "complete").read_text()
    return dict(pane_term=term, frame_hex=output[:end].hex(), frame_ms=round(elapsed*1000, 3),
                client_exit=status, acknowledged=True)


def run(host, features=""):
    with tempfile.TemporaryDirectory(dir=".") as temp:
        directory = Path(temp).resolve()
        command = []
        if host == "tmux":
            config = directory / "tmux.conf"
            config.write_text("set -g status off\nset -g set-titles off\n")
            command = ["tmux", "-S", str(directory / "s"), "-f", str(config)]
            if features:
                command += ["-T", features]
            command.append("new-session")
        elif host == "screen":
            command = ["screen", "-m", "-S", directory.name, "-c", "/dev/null"]
        capture = frame(directory, command + [sys.executable, "-I", str(HERE), "emit", str(directory)])
        return dict(host=host, features=features, **capture)


def main():
    # [LAW:effects-at-boundaries] Keep discovery and local paths out of the published frame.
    info = subprocess.check_output(["infocmp", "-x", "xterm-256color"], env={"PATH": os.environ["PATH"]})
    entry = b"\n".join(line for line in info.splitlines() if not line.startswith(b"#"))
    if not entry.startswith(b"xterm-256color"):
        raise RuntimeError("Missing terminal description")
    version = subprocess.run(["screen", "-v"], capture_output=True, text=True)
    if version.returncode not in (0, 1) or not version.stdout.startswith("Screen version "):
        raise RuntimeError("Missing Screen version")
    return dict(method="M02.1", questions=["Q02.1", "Q03.1"],
                utc=datetime.now(timezone.utc).isoformat(), system=platform.system(),
                os_release=platform.mac_ver()[0] or platform.release(), arch=platform.machine(),
                python=platform.python_version(), recorder_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest(),
                tmux=subprocess.check_output(["tmux", "-V"], text=True).strip(),
                screen=version.stdout.strip(),
                term="xterm-256color", terminfo_sha256=hashlib.sha256(entry).hexdigest(),
                grid=[80,24], discovery_replies=False, stimulus_hex=STIMULUS.hex(),
                frames=[run("direct"), *(run("tmux", f) for f in FEATURES), run("screen")])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "emit":
        emit()
    elif len(sys.argv) == 1:
        print(json.dumps(main(), indent=2))
    else:
        raise SystemExit("Usage: python3 research/display/capture.py")
