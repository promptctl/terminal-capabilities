"""M08.3. Emit from an installed consumer into separate private client PTYs."""
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import platform
import select
import socket
import subprocess
import sys
import tempfile
import termios
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(ROOT)]
from clients import Client, collect, running, wait_for_exit
from handoff import configured, digest

GRID = ROOT / "foundations/transport/grid.mjs"
TERM = "xterm-256color"
CONFIG = "set -g status off\nset -g set-titles off\n"


def inventory(command, active, writer):
    # [LAW:no-ambient-temporal-coupling] Identify actual attached clients before releasing any bytes.
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        membership = command("list-clients", "-F", "#{client_pid}|#{client_width}|#{client_height}|#{client_termfeatures}")
        rows = {int(pid): fields for pid, *fields in (line.split("|") for line in membership.splitlines())}
        if set(rows) == {client.process.pid for client in active.values()}:
            if command("display-message", "-p", "#{pane_pid}") != str(writer):
                raise RuntimeError("different pane")
            return {key: dict(grid=[int(w), int(h)], features=features.split(","))
                    for key, client in active.items() for w, h, features in [rows[client.process.pid]]}
        time.sleep(.01)
    raise TimeoutError("wrong membership")


def seat():
    # [LAW:effects-at-boundaries] Screen needs a controlling terminal. Keep its owner alive through readback.
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    before = termios.tcgetattr(0)
    result = subprocess.run(["screen", "-m", "-S", "lab", "-c", "/dev/null", *sys.argv[2:]], timeout=12, cwd=os.environ["HOME"])
    after = termios.tcgetattr(0)
    termios.tcsetattr(0, termios.TCSANOW, before)
    Path(os.environ["HOME"], "teardown").write_text(json.dumps(dict(
        exit=result.returncode, changed=[i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]],
        lflag_delta=before[3] ^ after[3], restored=configured(termios.tcgetattr(0)) == configured(before))))
    result.check_returncode()


def finish_screen(client, root):
    # [LAW:no-ambient-temporal-coupling] Drain the final repaint while the session leader can still see its PTY.
    end = time.monotonic() + 5
    while client.process.poll() is None and time.monotonic() < end:
        if select.select([client.fd], [], [], .02)[0] and not os.read(client.fd, 8192):
            break
    if client.process.wait(timeout=2):
        raise RuntimeError("failed terminal supervisor")
    return json.loads((root / "teardown").read_bytes())


def trial(node, kind, count, version):
    start = time.monotonic_ns()
    with tempfile.TemporaryDirectory(dir="/tmp") as private, ExitStack() as stack:
        root = Path(private)
        env = dict(PATH=os.environ["PATH"], HOME=private, TERM=TERM, SCREENDIR=str(root / "screens"), SHELL="/bin/sh")
        (root / "screens").mkdir(mode=0o700)
        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(root / "p"))
        listener.listen(1)
        listener.settimeout(5)
        child = [node, str(Path("audience.mjs").resolve()), str(root / "p")]
        active = {}
        if kind == "tmux":
            (root / "rc").write_text(CONFIG)
            base = ["tmux", "-S", str(root / "s"), "-f", str(root / "rc")]

            def tmux(*args):
                return subprocess.check_output([*base, *args], env=env, timeout=4, text=True).strip()

            tmux("new-session", "-d", "-x", "80", "-y", "24", "-s", "lab", *child)
            server = int(tmux("display-message", "-p", "#{pid}"))

            def cleanup():
                if running(server):
                    tmux("kill-session", "-t", "lab")
                    wait_for_exit(server)

            stack.callback(cleanup)
            active["A"] = Client(stack, [*base, "-T", "hyperlinks", "attach-session", "-t", "lab"], env)
            if count == 2:
                active["B"] = Client(stack, [*base, "attach-session", "-t", "lab"], env)
        else:
            command = [sys.executable, "-IB", str(HERE), "seat"] if kind == "screen" else []
            active["A"] = Client(stack, command + child, env)
        # [LAW:no-ambient-temporal-coupling] Screen drains its initial repaint before starting the writer.
        startup = {key: bytearray() for key in active}
        deadline = time.monotonic() + 5
        while True:
            ready = select.select([listener, *(client.fd for client in active.values())], [], [],
                                  max(0, deadline - time.monotonic()))[0]
            if not ready or time.monotonic() > deadline:
                raise TimeoutError(f"{kind} writer missing after {sum(map(len, startup.values()))} bytes")
            if listener in ready:
                break
            for key, client in active.items():
                if client.fd in ready:
                    block = os.read(client.fd, 8192)
                    if not block or len(startup[key]) + len(block) > 65536:
                        raise RuntimeError("closed or excessive startup")
                    startup[key].extend(block)
        channel = stack.enter_context(listener.accept()[0])
        channel.settimeout(5)
        stream = stack.enter_context(channel.makefile("rb"))
        ready = json.loads(stream.readline())
        writer = ready.pop("pid")
        if kind == "tmux":
            members = inventory(tmux, active, writer)
        else:
            members = {"A": dict(grid=list(os.get_terminal_size(active["A"].slave)), features=[])}
        targets = []
        for recipient, info in members.items():
            features = info["features"]
            hops = []
            if kind != "direct":
                layer = dict(kind=kind, profile="E04", version=version)
                if kind == "tmux":
                    layer.update(hyperlinks="hyperlinks" in features, usstyle="usstyle" in features)
                hops.append(layer)
            targets.append(dict(recipient=recipient, path=dict(hops=hops, end="display")))
        channel.sendall(json.dumps(targets).encode() + b"\n")
        report = json.loads(stream.readline())
        observed = {name: collect(client.fd, b"FINISH") for name, client in active.items()}
        for key, output in observed.items():
            output["hex"] = startup[key].hex() + output["hex"]
        if kind == "tmux":
            if inventory(tmux, active, writer) != members:
                raise RuntimeError("client set changed")
            for client in active.values():
                tmux("detach-client", "-t", os.ttyname(client.slave))
        channel.sendall(b"stop\n")
        unchanged = json.loads(stream.readline())["unchanged"]
        channel.shutdown(socket.SHUT_WR)
        teardown = {key: finish_screen(client, root) if kind == "screen" else client.finish()
                    for key, client in active.items()}
        if kind == "tmux":
            wait_for_exit(server)
        if kind == "screen" and list((root / "screens").glob("*.lab")):
            raise RuntimeError("session still attached")
    # [LAW:effects-at-boundaries] Interpret the observed client stream without access to the advice.
    for output in observed.values():
        raw = bytes.fromhex(output["hex"])
        if any(field in raw for field in (private.encode(), os.fsencode(Path.cwd()))):
            raise ValueError("local path in client output")
        data = json.dumps(dict(hex=output["hex"], inspectGrid=True))
        endpoint = subprocess.check_output([node, GRID], text=True, input=data + "\n", timeout=5)
        output["parser"] = json.loads(endpoint)
    return dict(kind=kind, members=members, writer=ready, report=report, observed=observed,
                writer_unchanged=unchanged, teardown=teardown, elapsed_ns=time.monotonic_ns() - start)


if __name__ == "__main__":
    if sys.argv[1] == "seat":
        seat()
        raise SystemExit(0)
    node, version, sha, package, destination = sys.argv[1:]
    mux = subprocess.check_output(["tmux", "-V"], text=True).strip()
    screen = subprocess.run(["screen", "-v"], capture_output=True, text=True, timeout=5)
    if screen.returncode not in (0, 1) or not screen.stdout.startswith("Screen version "):
        raise RuntimeError("unrecognised screen version")
    engine = ROOT / "display/node_modules/@xterm/headless/package.json"
    record = dict(question="Q08.1", method="M08.3", utc=datetime.now(timezone.utc).isoformat(),
                  platform=platform.platform(), python=platform.python_version(), node=version, package=package,
                  sha256=sha, recorder_sha256=digest(HERE), client_sha256=digest(ROOT / "clients.py"),
                  consumer_sha256=digest("audience.mjs"), grid_sha256=digest(GRID),
                  engine=json.loads(engine.read_bytes())["version"], term=TERM, tmux=mux,
                  config=CONFIG, screen=screen.stdout.strip(), pendin=getattr(termios, "PENDIN", 0))
    record["trials"] = [trial(node, "direct", 1, None), trial(node, "screen", 1, screen.stdout.split()[2]),
                        trial(node, "tmux", 1, mux.split()[1]), trial(node, "tmux", 2, mux.split()[1])]
    with open(destination, "x") as out:
        json.dump(record, out, indent=2)
        out.write("\n")
