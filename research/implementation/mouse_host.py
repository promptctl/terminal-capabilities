"""Own one direct or isolated tmux PTY and relay bytes to the browser widget."""
import argparse
import fcntl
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
    socket = root / "socket"
    config = root / "tmux.conf"
    base = ["tmux", "-S", str(socket), "-f", str(config)]
    server_started = False
    if args.route == "pane":
        config.write_text("set -g status off\nset -g history-limit 100\nset -g mouse " + args.mouse_option + "\n",
                          encoding="utf-8")
        subprocess.run(base + ["new-session", "-d", "-s", "probe", "-x", "80", "-y", "24"] + command,
                       check=True, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, timeout=5)
        server_started = True
        program = base + ["attach-session", "-t", "probe"]
    else:
        program = command

    pid, master = pty.fork()
    if pid == 0:
        os.execvpe(program[0], program, env)
    fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    record = {"route": args.route, "mouse_option": args.mouse_option, "tmux": tmux,
              "term": env["TERM"], "initial_size": [80, 24], "exit": None,
              "cleanup": {"server_stopped": False}}
    send(kind="ready", host=record)
    running = True
    try:
        while running:
            readable, _, _ = select.select([master, sys.stdin.buffer], [], [], .25)
            if master in readable:
                try:
                    data = os.read(master, 32768)
                except OSError:
                    break
                if not data:
                    break
                send(kind="output", hex=data.hex())
            if sys.stdin.buffer in readable:
                line = sys.stdin.buffer.readline()
                if not line:
                    break
                event = json.loads(line)
                if "input" in event:
                    data = bytes.fromhex(event["input"])
                    os.write(master, data)
                elif "resize" in event:
                    columns, rows = event["resize"]
                    fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))
                    record["resizes"] = record.get("resizes", []) + [[columns, rows]]
                elif event.get("close"):
                    os.write(master, bytes([30]))
                    running = False
        try:
            _, status = os.waitpid(pid, 0)
            record["exit"] = os.waitstatus_to_exitcode(status)
        except ChildProcessError:
            record["exit"] = None
    finally:
        os.close(master)
        if server_started:
            result = subprocess.run(base + ["kill-server"], env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3)
            record["cleanup"]["server_stopped"] = result.returncode == 0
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
