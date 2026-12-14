"""M08.2. One private tmux pane, independent client PTYs and a separate control socket."""
import array
import fcntl
import hashlib
import json
import os
import platform
import pty
import select
import socket
import subprocess
import sys
import tempfile
import termios
import time
import tty
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
QUERY = b"\033[6n"
MOVE = b"\033[7;13H"
WRAPPED = b"\033Ptmux;" + (MOVE + QUERY).replace(b"\033", b"\033\033") + b"\033\\"
ANSWER = b"l\033[7;13Rr"


def send(fd, data):
    if os.write(fd, data) != len(data):
        raise RuntimeError("Short terminal write")


def collect(fd, boundary=None):
    """Bounded pane window or a client stream through a painted barrier."""
    start = time.monotonic_ns()
    limit = start + (3_000_000_000 if boundary else 150_000_000)
    chunks = bytearray()
    while boundary is None or boundary not in chunks:
        remaining = limit - time.monotonic_ns()
        if remaining <= 0 or not select.select([fd], [], [], remaining / 1e9)[0]:
            if boundary:
                raise TimeoutError(f"Missing {boundary!r}, last client bytes {chunks[-120:]!r}")
            break
        part = os.read(fd, 8192)
        if not part or len(chunks) + len(part) > 65536:
            raise RuntimeError("Closed or excessive terminal output")
        chunks.extend(part)
    return dict(hex=chunks.hex(), elapsed_ns=time.monotonic_ns() - start)


def pane(path):
    # [LAW:effects-at-boundaries] Controller messages never enter the tested byte stream.
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(12)
        channel.connect(path)
        if os.ttyname(0) != os.ttyname(1):
            raise RuntimeError("Unpaired pane")
        before = termios.tcgetattr(0)
        try:
            tty.setraw(0)
            channel.sendall(json.dumps({"pane_term": os.environ["TERM"]}).encode() + b"\n")
            for line in channel.makefile("rb"):
                op = line.strip()
                if op == b"stop":
                    break
                if op == b"read":
                    result = collect(0)
                elif op == b"pending":
                    count = array.array("i", [0])
                    fcntl.ioctl(0, termios.FIONREAD, count, True)
                    result = {"pending": count[0]}
                else:
                    data = bytes.fromhex(op.decode())
                    send(1, data)
                    result = {"sent": data.hex()}
                channel.sendall(json.dumps(result).encode() + b"\n")
        finally:
            termios.tcsetattr(0, termios.TCSAFLUSH, before)
        channel.sendall(json.dumps({"restored": termios.tcgetattr(0) == before}).encode() + b"\n")


class Client:
    """One attached tmux process and the display side of its terminal."""
    def __init__(self, stack, command, env):
        master, slave = pty.openpty()
        stack.callback(os.close, master)
        stack.callback(os.close, slave)
        self.fd, self.slave = master, slave
        self.before = termios.tcgetattr(slave)
        termios.tcsetwinsize(slave, (24, 80))
        self.process = subprocess.Popen(command, env=env, stdin=slave, stdout=slave, stderr=slave,
                                        start_new_session=True)
        stack.callback(self.abort)

    def abort(self):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=3)

    def finish(self):
        # Consume output while the client restores its tty on exit.
        stop = time.monotonic() + 4
        while self.process.poll() is None and time.monotonic() < stop:
            if select.select([self.fd], [], [], 0.02)[0]:
                os.read(self.fd, 8192)
        code = self.process.wait(timeout=1)
        # Compare before fixing up the disposable fixture. Darwin leaves PENDIN on detach.
        after = termios.tcgetattr(self.slave)
        changed = [i for i, (a, b) in enumerate(zip(self.before, after)) if a != b]
        lflag_delta = self.before[3] ^ after[3]
        # The exited client's final output can block a draining ioctl indefinitely.
        termios.tcflush(self.slave, termios.TCIOFLUSH)
        termios.tcsetattr(self.slave, termios.TCSANOW, self.before)
        restored = termios.tcgetattr(self.slave) == self.before
        if code or not restored:
            raise RuntimeError(f"Client exit {code}, termios restored {restored}")
        return dict(exit=code, changed=changed, lflag_delta=lflag_delta, restored=restored)


def running(pid):
    # Signal 0 checks existence without delivering a signal. Never log the PID.
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_for_exit(pid):
    deadline = time.monotonic() + 4
    while running(pid):
        if time.monotonic() >= deadline:
            raise RuntimeError("Private server still running")
        time.sleep(0.01)


def study(folder, stack, record):
    env = {"PATH": os.environ["PATH"], "HOME": str(folder), "TERM": "xterm-256color"}
    config = "set -g status off\nset -g set-titles off\nset -g allow-passthrough on\n"
    (folder / "conf").write_text(config)
    base = ["tmux", "-S", str(folder / "t"), "-f", str(folder / "conf")]

    def tmux(*args, check=True):
        return subprocess.run([*base, *args], env=env, capture_output=True, text=True,
                              check=check, timeout=4)

    listener = stack.enter_context(socket.socket(socket.AF_UNIX))
    listener.bind(str(folder / "p"))
    listener.listen(1)
    listener.settimeout(5)
    tmux("new-session", "-d", "-x", "80", "-y", "24", "-s", "lab",
         sys.executable, "-I", str(HERE), "--pane", str(folder / "p"))
    server = None

    def cleanup():
        if server is None or running(server):
            result = tmux("kill-session", "-t", "lab", check=False)
            if server is None or (result.returncode and running(server)):
                result.check_returncode()
            if server is not None:
                wait_for_exit(server)

    stack.callback(cleanup)
    server = int(tmux("display-message", "-p", "#{pid}").stdout)
    if server <= 1 or not running(server):
        raise RuntimeError("Cannot identify the private server")
    record["server_observed"] = True
    channel = stack.enter_context(listener.accept()[0])
    channel.settimeout(5)
    reader = stack.enter_context(channel.makefile("rb"))
    record["pane_term"] = json.loads(reader.readline())["pane_term"]
    info = subprocess.check_output(["infocmp", "-x", env["TERM"]], env=env, timeout=4)
    entry = b"\n".join(line for line in info.splitlines() if not line.startswith(b"#"))
    if not entry.startswith(env["TERM"].encode()):
        raise RuntimeError("Missing outer terminfo")
    record["terminfo_sha256"] = hashlib.sha256(entry).hexdigest()

    def ask(action):
        channel.sendall(action.encode() + b"\n")
        return json.loads(reader.readline())

    # [LAW:one-source-of-truth] The same input as the independent six-path study.
    e04 = (HERE.parent / "evidence/E04.json").read_bytes()
    stimulus = bytes.fromhex(json.loads(e04)["stimulus_hex"])
    events = record["events"] = []
    record.update(config=config, discovery_replies=False, stimulus_sha256=hashlib.sha256(e04).hexdigest())
    active = {}
    start = time.monotonic_ns()

    def log(kind, **data):
        events.append(dict(kind=kind, ns=time.monotonic_ns() - start, **data))

    def attach(name, features):
        options = ["-T", features] if features else []
        command = [*base, *options, "attach-session", "-t", "lab"]
        active[name] = Client(stack, command, env)
        log("attach", client=name, features=features)

    def detach(name):
        client = active.pop(name)
        tmux("detach-client", "-t", os.ttyname(client.slave))
        log("detach", client=name, **client.finish())

    initial = tmux("display-message", "-p", "#{pane_id}|#{pane_pid}").stdout.strip()

    def membership():
        # [LAW:no-ambient-temporal-coupling] Observe the actual client set before each change in stimulus.
        deadline = time.monotonic() + 4
        while True:
            info = tmux("list-clients", "-F",
                        "#{client_pid}|#{client_width}|#{client_height}|#{client_termname}|#{client_termfeatures}")
            clients = {int(pid): rest for pid, *rest in (s.split("|") for s in info.stdout.splitlines())}
            if set(clients) == {c.process.pid for c in active.values()}:
                break
            if time.monotonic() > deadline:
                raise TimeoutError("Client membership mismatch")
            time.sleep(0.01)
        result = {}
        for name, client in active.items():
            width, height, term, features = clients[client.process.pid]
            result[name] = dict(grid=[int(width), int(height)], term=term, features=features.split(","))
        state = tmux("display-message", "-p",
                     "#{pane_id}|#{pane_pid}|#{pane_width}|#{pane_height}|#{allow-passthrough}").stdout.strip()
        identity, width, height, gate = state.rsplit("|", 3)
        if identity != initial or (width, height) != ("80", "24"):
            raise RuntimeError("Pane or geometry changed")
        log("membership", clients=result, pane_grid=[80, 24], same_pane=True, gate=gate)

    def display(label, payload):
        marker = label.encode()
        sent = ask((payload + b"\033[2;1H" + marker).hex())
        outputs = {name: collect(client.fd, marker) for name, client in active.items()}
        log("output", label=label, clients=outputs, **sent)
        if label in ("FORWARD", "FRESH"):
            for name, stream in outputs.items():
                if MOVE + QUERY not in bytes.fromhex(stream["hex"]):
                    raise RuntimeError(f"{label} missing at {name}, cannot attribute scripted input")

    def paint(label):
        membership()
        # Erase the old row in an acknowledged frame so a delta redraw cannot pass as a fresh label.
        display("WIPE" + label, b"\033[H\033[2J")
        display("SHOW" + label, b"\033[H" + stimulus)

    def inject(name, data):
        send(active[name].fd, data)
        log("inject", client=name, hex=data.hex())

    def read(label):
        log("read", label=label, **ask("read"))

    def probe(label, query):
        display(label, query)
        read(label)

    attach("B", "")
    paint("ONE")
    attach("A", "hyperlinks,usstyle")
    paint("TWO")
    tmux("set-option", "-w", "allow-passthrough", "off")
    membership()
    probe("NATIVE", QUERY)
    probe("BLOCKED", WRAPPED)
    tmux("set-option", "-w", "allow-passthrough", "on")
    membership()
    probe("FORWARD", WRAPPED)
    for name in ("A", "B"):
        inject(name, name.encode())
        read(name)
    inject("B", ANSWER)
    # A queued answer and a late write are distinct experiments.
    deadline = time.monotonic() + 3
    while True:
        pending = ask("pending")["pending"]
        if pending >= len(ANSWER) or time.monotonic() >= deadline:
            break
        time.sleep(0.01)
    log("queue", pending=pending)
    detach("B")
    paint("THREE")
    read("queued")
    attach("C", "hyperlinks,usstyle")
    paint("FOUR")
    inject("A", ANSWER)
    read("held")
    probe("FRESH", WRAPPED)
    inject("C", b"C")
    read("C")
    inject("C", ANSWER)
    read("fresh")
    detach("C")
    detach("A")
    restored = ask("stop")["restored"]
    wait_for_exit(server)
    if not restored:
        raise RuntimeError("Pane termios did not restore")
    log("cleanup", pane_restored=restored, server_exited=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--pane":
        pane(sys.argv[2])
    elif len(sys.argv) == 1:
        record = dict(method="M08.2", question="Q08.1", utc=datetime.now(timezone.utc).isoformat(),
                      system=platform.system(), release=platform.release(), arch=platform.machine(),
                      python=platform.python_version(), macos=platform.mac_ver()[0],
                      tmux=subprocess.check_output(["tmux", "-V"], text=True).strip(),
                      recorder_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest())
        try:
            with tempfile.TemporaryDirectory(dir=".") as directory, ExitStack() as resources:
                study(Path(directory).resolve(), resources, record)
        except BaseException as error:
            record["failure"] = type(error).__name__
            raise
        finally:
            print(json.dumps(record, indent=2))
    else:
        raise SystemExit("Usage: python3 -I research/clients.py")
