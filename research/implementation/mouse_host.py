"""Own one direct or isolated tmux PTY and relay bytes to the browser widget."""
import argparse
import fcntl
import hashlib
import json
import os
import pty
import select
import signal
import struct
import subprocess
import sys
import termios
import time
from pathlib import Path


def send(**value):
    print(json.dumps(value), flush=True)


def run(args):
    root = Path(args.root).resolve()
    tmux = subprocess.check_output(["tmux", "-V"], text=True).strip() if args.route == "pane" else None
    env = dict(os.environ, HOME=str(root), TERM="xterm-256color", LC_ALL="C", TMUX_TMPDIR=str(root))
    command = [sys.executable, "-I", args.child, "--record", args.record,
               "--modes", args.modes, "--mouse-option", args.mouse_option]
    session = "mouse-" + hashlib.sha256(str(root).encode()).hexdigest()[:10]
    socket = root / "socket"
    config = root / "tmux.conf"
    base = ["tmux", "-S", str(socket), "-f", str(config)]
    server_started = False
    if args.route == "pane":
        config.write_text("set -g status off\nset -g history-limit 100\nset -g mouse " + args.mouse_option + "\n",
                          encoding="utf-8")
        subprocess.run(base + ["new-session", "-d", "-s", session, "-x", "80", "-y", "24"] + command,
                       check=True, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, timeout=5)
        server_started = True
        program = base + ["attach-session", "-t", session]
    else:
        program = command

    pid, master = pty.fork()
    if pid == 0:
        os.execvpe(program[0], program, env)
    fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    record = {"route": args.route, "mouse_option": args.mouse_option, "tmux": tmux,
              "term": env["TERM"], "session": session if server_started else None,
              "initial_size": [80, 24], "exit": None,
              "cleanup": {"session_absent": not server_started, "forced_session_close": False}}
    send(kind="ready", host=record)
    running = True
    pending = bytearray()
    closing_deadline = None
    try:
        while running:
            timeout = .25 if closing_deadline is None else max(0, min(.25, closing_deadline - time.monotonic()))
            readable, _, _ = select.select([master, 0], [], [], timeout)
            if closing_deadline is not None and time.monotonic() >= closing_deadline:
                os.kill(pid, signal.SIGTERM)
                break
            if master in readable:
                try:
                    data = os.read(master, 32768)
                except OSError:
                    break
                if not data:
                    break
                send(kind="output", hex=data.hex())
            if 0 in readable:
                chunk = os.read(0, 65536)
                if not chunk:
                    break
                pending.extend(chunk)
                while b"\n" in pending:
                    line, _, rest = pending.partition(b"\n")
                    pending = bytearray(rest)
                    event = json.loads(line)
                    if "input" in event:
                        os.write(master, bytes.fromhex(event["input"]))
                    elif "resize" in event and closing_deadline is None:
                        columns, rows = event["resize"]
                        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))
                        record["resizes"] = record.get("resizes", []) + [[columns, rows]]
                    elif event.get("close"):
                        if closing_deadline is None:
                            os.write(master, bytes([30]))
                            closing_deadline = time.monotonic() + 3
        try:
            _, status = os.waitpid(pid, 0)
            record["exit"] = os.waitstatus_to_exitcode(status)
        except ChildProcessError:
            record["exit"] = None
    finally:
        os.close(master)
        if server_started:
            exists = subprocess.run(base + ["has-session", "-t", session], env=env,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, timeout=3)
            try:
                if exists.returncode == 0:
                    result = subprocess.run(base + ["kill-session", "-t", session], env=env,
                                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, timeout=3)
                    record["cleanup"]["forced_session_close"] = result.returncode == 0
                absent = subprocess.run(base + ["has-session", "-t", session], env=env,
                                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, timeout=3)
                record["cleanup"]["session_absent"] = absent.returncode != 0
                record["cleanup"]["socket_absent"] = not socket.exists()
            except (OSError, subprocess.SubprocessError) as error:
                record["cleanup"]["session_absent"] = False
                record["cleanup"]["error"] = type(error).__name__
        send(kind="closed", host=record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--route", choices=("direct", "pane"), required=True)
    parser.add_argument("--mouse-option", choices=("none", "off", "on"), required=True)
    parser.add_argument("--modes", required=True)
    parser.add_argument("--record", required=True)
    parser.add_argument("--root", required=True)
    parser.add_argument("--child", required=True)
    run(parser.parse_args())
