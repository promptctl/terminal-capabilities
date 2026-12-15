"""Record the real child, multiplexer client and replying grid at the same barriers."""
import asyncio
from contextlib import asynccontextmanager, ExitStack
from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import select
import shlex
import socket
import struct
import subprocess
import sys
import tempfile
import termios
import time
import tty

HERE = Path(__file__).resolve()
GRID = HERE.with_name("grid.mjs")
LABEL = b"\x1b[2J\x1b[H[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\]END"
QUERY = b"\x1b[3;7H\x1b[6n"
CASES = ("direct", "ssh-pty", "ssh-pipe", "tmux", "screen", "tmux-screen", "screen-tmux", "zellij")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry(fd):
    if not os.isatty(fd):
        return None
    rows, cols, w, h = struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, bytes(8)))
    return [cols, rows, w, h]


def publish(path, data):
    scratch = path.with_suffix(".part")
    scratch.write_text(json.dumps(data))
    scratch.rename(path)


def writer(root, phases):
    before = termios.tcgetattr(0) if os.isatty(0) else None
    result = dict(term=os.environ.get("TERM"), colour=os.environ.get("COLORTERM"),
                  tunnel={k: k in os.environ for k in ("TMUX", "STY", "ZELLIJ")}, stages=[])
    try:
        if before:
            tty.setraw(0, termios.TCSANOW)
        publish(root / "ready", True)
        for index in range(phases):
            end = time.monotonic() + 8
            while not (root / f"go{index}").exists():
                if time.monotonic() > end:
                    raise TimeoutError("controller absent")
                time.sleep(.005)
            try:
                with open("/dev/tty", "rb", buffering=0) as control:
                    ctty = geometry(control.fileno())
            except OSError as error:
                if error.errno not in (errno.ENXIO, errno.ENODEV, errno.ENOTTY):
                    raise
                ctty = None
            frame = (LABEL if index == 0 else b"") + QUERY
            step = dict(ctty=ctty, writer=geometry(1), stdin=geometry(0), request=frame.hex(),
                        sent=time.monotonic_ns())
            if os.write(1, frame) != len(frame):
                raise RuntimeError("short write")
            received = []
            until = time.monotonic() + .35
            while (left := until - time.monotonic()) > 0 and select.select([0], [], [], left)[0]:
                data = os.read(0, 4096)
                if not data or len(received) > 16:
                    raise RuntimeError("unexpected input")
                received.append([time.monotonic_ns(), data.hex()])
            step.update(received=received, end=time.monotonic_ns())
            result["stages"].append(step)
            publish(root / f"seen{index}", True)
        while not (root / "exit").exists():
            if time.monotonic() > end:
                raise TimeoutError("no release")
            time.sleep(.005)
    finally:
        if before:
            termios.tcsetattr(0, termios.TCSAFLUSH, before)
            result["restored"] = termios.tcgetattr(0) == before
        publish(root / "result", result)


def own():
    os.setsid()
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)


def command(root, path, phases, zellij):
    (root / "screenrc").write_text("startup_message off\nvbell off\n")
    (root / "tmuxrc").write_text("set -g status off\nset -g set-titles off\n"
                                 "set -as terminal-features ',*:hyperlinks'\n")
    cmd = [sys.executable, "-I", str(HERE), "--child", str(root), str(phases)]
    for layer in reversed(path.split("-")):
        if layer == "tmux":
            cmd = ["tmux", "-S", str(root / "mux"), "-f", str(root / "tmuxrc"),
                   "new-session", "-s", "marks", *cmd]
        elif layer == "screen":
            cmd = ["screen", "-c", str(root / "screenrc"), "-S", "marks", *cmd]
        elif layer == "zellij":
            executable = root / "probe"
            executable.write_text("#!/bin/sh\nexec " + shlex.join(cmd) + "\n")
            executable.chmod(0o700)
            config = root / "study.kdl"
            config.write_text("pane_frames false\nshow_setup_screen false\nshow_startup_tips false\nshow_release_notes false\n"
                              f'session_serialization false\ndefault_shell "{executable}"\n')
            cmd = [str(zellij), "--config", str(config), "-s", "tc-probe"]
    return cmd


@asynccontextmanager
async def local():
    async def transfer(direction, data):
        return data
    yield transfer


async def observe(root, path, zellij, record, stack):
    env = dict(PATH="/opt/homebrew/bin:/usr/bin:/bin", HOME=str(root), SHELL="/bin/sh",
               LANG="en_US.UTF-8", SCREENDIR=str(root / "screens"), ZELLIJ_SOCKET_DIR=str(root / "sockets"),
               XDG_RUNTIME_DIR=str(root), XDG_CONFIG_HOME=str(root), XDG_CACHE_HOME=str(root))
    if path != "ssh-pipe":
        env["TERM"] = "xterm-256color"
    for var in ("SCREENDIR", "ZELLIJ_SOCKET_DIR"):
        Path(env[var]).mkdir(mode=0o700)
    steps = ["initial", "split", "joined", "resize"] if path == "tmux" else ["initial", "resize"]
    cmd = command(root, path, len(steps), zellij)
    parser = subprocess.Popen(["node", GRID], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    proc = None
    record["frames"] = []
    remote = path.startswith("ssh-")
    transport = (channel.route(record.setdefault("channel", {}), path == "ssh-pty", "xterm-256color", (80, 24))
                 if remote else local())

    def grid(**kwargs):
        print(json.dumps(kwargs), file=parser.stdin, flush=True)
        if not select.select([parser.stdout], [], [], 3)[0]:
            raise TimeoutError("grid unavailable")
        return json.loads(parser.stdout.readline())

    def mux(*args):
        return subprocess.run(["tmux", "-S", root / "mux", *args], env=env, check=True,
                              capture_output=True, text=True, timeout=3).stdout.strip()

    try:
        async with transport as transfer:
            if path == "ssh-pipe":
                proc = subprocess.Popen(cmd, env=env, cwd=root, start_new_session=True, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                rx, tx = proc.stdout.fileno(), proc.stdin.fileno()
                slave = None
            else:
                master, slave = os.openpty()
                stack.callback(os.close, master)
                stack.callback(os.close, slave)
                termios.tcsetwinsize(slave, (24, 80))
                proc = subprocess.Popen(cmd, env=env, cwd=root, stdin=slave, stdout=slave, stderr=slave,
                                        preexec_fn=own)
                rx = tx = master

            async def pump(seconds, gate=None):
                end = time.monotonic() + seconds
                while (left := end - time.monotonic()) > 0:
                    if gate and (root / gate).exists():
                        return
                    if not select.select([rx], [], [], min(left, .025))[0]:
                        if proc.poll() is not None:
                            break
                        continue
                    data = os.read(rx, 16384)
                    if not data:
                        break
                    if len(events) > 500:
                        raise RuntimeError("excess client output")
                    forwarded = await transfer("out", data)
                    event = dict(at=time.monotonic_ns(), data=forwarded.hex())
                    events.append(event)
                    response = grid(hex=event["data"])
                    event["replies"] = response["replies"]
                    for reply in event["replies"]:
                        answer = await transfer("in", bytes.fromhex(reply))
                        if os.write(tx, answer) != len(answer):
                            raise RuntimeError("short response")
                    event["end"] = time.monotonic_ns()
                if gate:
                    raise TimeoutError(gate)

            for i, stage in enumerate(steps):
                events = []
                frame = dict(stage=stage, events=events)
                record["frames"].append(frame)
                if i == 0:
                    await pump(6, "ready")
                    if path == "zellij":
                        record["socket_seen"] = any(p.is_socket() for p in (root / "sockets").rglob("*"))
                if stage == "split":
                    other = mux("split-window", "-d", "-h", "-P", "-F", "#{pane_id}",
                                "-t", "marks:0.0", "sleep", "12")
                if stage == "joined":
                    mux("kill-pane", "-t", other)
                if stage == "resize":
                    target = [92, 28]
                    grid(size=target)
                    if path == "ssh-pty":
                        frame["server"] = await transfer("resize", target)
                    if slave is not None:
                        termios.tcsetwinsize(slave, tuple(reversed(target)))
                await pump(.35)
                frame["client"] = geometry(slave) if slave is not None else None
                if path == "tmux":
                    frame["pane"] = list(map(int, mux("display-message", "-p", "-t", "marks:0.0",
                                                      "#{pane_width} #{pane_height}").split()))
                (root / f"go{i}").touch()
                await pump(3, f"seen{i}")
                await pump(.05)
                frame["grid"] = grid(inspectGrid=True)["grid"]
            (root / "exit").touch()
            # Screen and tmux may wait for the client PTY to drain before they close.
            end = time.monotonic() + 4
            record["teardown_bytes"] = 0
            while proc.poll() is None and time.monotonic() < end:
                if select.select([rx], [], [], .05)[0]:
                    try:
                        data = os.read(rx, 16384)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        break
                    if not data:
                        break
                    record["teardown_bytes"] += len(data)
            record["exit"] = proc.wait(timeout=4)
            if path == "ssh-pipe":
                record["stderr_bytes"] = len(proc.stderr.read())
            record["writer"] = json.loads((root / "result").read_bytes())
            if "tmux" in path:
                check = subprocess.run(["tmux", "-S", root / "mux", "has-session", "-t", "marks"],
                                       capture_output=True, timeout=2, env=env)
                record["no_session"] = check.returncode == 1 and (
                    b"no server" in check.stderr or b"No such file" in check.stderr)
            if "screen" in path:
                record["screen_closed"] = not list((root / "screens").iterdir())
            if path == "zellij":
                record["socket_closed"] = not any(p.is_socket() for p in (root / "sockets").rglob("*"))
    finally:
        if proc and proc.poll() is None:
            if path == "zellij":
                try:
                    subprocess.run([zellij, "kill-session", "tc-probe"], capture_output=True, env=env, timeout=3)
                except subprocess.TimeoutExpired:
                    record["close_timeout"] = True
            if "tmux" in path:
                subprocess.run(["tmux", "-S", root / "mux", "kill-session", "-t", "marks"],
                               env=env, timeout=3, capture_output=True)
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        parser.stdin.close()
        record["parser_exit"] = parser.wait(timeout=3)


async def main(zellij, cases):
    def version(*cmd):
        return subprocess.check_output(cmd, text=True, timeout=3).strip()

    screen = subprocess.run(["screen", "--version"], capture_output=True, text=True, timeout=3)
    if not screen.stdout.startswith("Screen version ") or screen.returncode not in (0, 1):
        raise RuntimeError("missing Screen build")
    run = dict(question="Q16.1", method="M16.1d", recorder_sha256=sha(HERE),
               channel_sha256=sha(channel.__file__), grid_sha256=sha(GRID),
               utc=datetime.now(timezone.utc).isoformat(), system=platform.mac_ver()[0],
               python=platform.python_version(), node=version("node", "--version"),
               engine=json.loads((HERE.parents[2] / "display/node_modules/@xterm/headless/package.json").read_bytes())["version"],
               tmux=version("tmux", "-V"), screen=screen.stdout.strip(), screen_version_exit=screen.returncode,
               zellij=version(zellij, "--version"), zellij_sha256=sha(zellij), cases={})
    for path in cases:
        record = run["cases"][path] = {}
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp, ExitStack() as stack:
            try:
                await observe(Path(tmp), path, zellij, record, stack)
            except Exception as error:
                record["failure"] = type(error).__name__
                if isinstance(error, OSError):
                    record["errno"] = error.errno
                if isinstance(error, TimeoutError):
                    record["gate"] = str(error)[:24]
            for frame in record.get("frames", []):
                for event in frame["events"]:
                    data = bytes.fromhex(event["data"])
                    if any(token.encode() in data for token in (socket.gethostname(), str(Path.home()), tmp)):
                        raise RuntimeError("unexpected host, path or private session in capture")
        record["removed"] = not Path(tmp).exists()
    print(json.dumps(run, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        writer(Path(sys.argv[2]), int(sys.argv[3]))
    else:
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(HERE.parents[1]))
        import channel
        asyncio.run(main(Path(sys.argv[1]).resolve(), sys.argv[2:] or CASES))
