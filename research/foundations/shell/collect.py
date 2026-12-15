"""Run a disposable interactive Zsh and follow OSC 133 through to kitty's command selector."""
import fcntl
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import termios
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import surface

INIT = r"""
PS1='STUDY> '
if [[ $EMBED == 1 ]]; then PS1=$'%{\033]133;A\007%}'"$PS1"; fi
unsetopt PROMPT_SP
function good { local n; for n in {1..32}; do print -r -- ALPHA$n; done; return 0 }
function bad { local n; for n in {1..32}; do print -r -- BETA$n; done; return 7 }
function precmd {
    local status_code=$?
    print -r -- "$status_code" >> "$HOME/status"
    if [[ $EXPLICIT == 1 ]]; then
        if [[ -n $previous ]]; then printf '\033]133;D;%d\007' "$status_code"; fi
        if [[ $EMBED != 1 ]]; then printf '\033]133;A\007'; fi
    fi
}
function preexec {
    previous=1
    if [[ $EXPLICIT == 1 ]]; then printf '\033]133;C\007'; fi
}
if [[ $INTEGRATION == 1 ]]; then
    export KITTY_SHELL_INTEGRATION='enabled no-title no-cwd no-complete no-cursor no-sudo'
    autoload -Uz -- "$MODULE"
    kitty-integration
    unfunction kitty-integration
fi
print -r ready > "$HOME/started"
while [[ ! -e $HOME/start ]]; do sleep 0.02; done
"""
MARK = re.compile(rb"\x1b\]133;([^\x07\x1b]*)(?:\x07|\x1b\\)")
MODES = ("none", "explicit", "host", "both")


def foreground():
    os.setsid()
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)


def marks(stream):
    return [m[1].decode() for m in MARK.finditer(stream)]


def inspect(root, extent):
    text = surface.control(root, "get-text", "--extent", extent)
    return dict(markers=re.findall(r"(?m)^(?:ALPHA|BETA)\d+$", text),
                prompt=text.count("STUDY>"), other=[x[:12] for x in text.splitlines()
                if x.strip() and "STUDY>" not in x and not re.fullmatch(r"(?:ALPHA|BETA)\d+", x)][:3])


def listing(root):
    window, = json.loads(surface.control(root, "ls"))
    tab, = window["tabs"]
    pane, = tab["windows"]
    return {k: pane[k] for k in ("at_prompt", "last_cmd_exit_status", "last_cmd_exit_code",
                                "last_cmd_output") if k in pane and type(pane[k]) in (int, bool)}


def trial(root, path, row, slave, master):
    module = (Path((root / "kitten").read_text()).parents[1] /
              "Resources/kitty/shell-integration/zsh/kitty-integration")
    row.update(zsh=subprocess.check_output(["/bin/zsh", "--version"], text=True).strip(),
               module=surface.digest(module))
    pane = path.endswith("-pane")
    mode = path.split("-")[0]
    env = dict(HOME=str(root), ZDOTDIR=str(root), PATH="/opt/homebrew/bin:/usr/bin:/bin",
               TERM="xterm-kitty", SHELL="/bin/zsh", LANG="en_US.UTF-8", MODULE=str(module),
               EXPLICIT=str(int(mode in ("explicit", "both"))),
               EMBED=str(int(path == "explicit-embedded-pane")),
               INTEGRATION=str(int(mode in ("host", "both"))))
    (root / ".zshrc").write_text(INIT)
    cmd = ["/bin/zsh", "-d", "-i"]
    tmux = ["tmux", "-S", root / "nested"]
    if pane:
        description = module.parents[2] / "terminfo"
        env["TERMINFO"] = str(description)
        row["description"] = surface.digest(description / "78" / "xterm-kitty")
        (root / "conf").write_text("set -g status off\nset -g set-titles off\n")
        cmd = [*tmux, "-f", root / "conf", "new-session", "-s", "probe", *cmd]
    stream = bytearray()
    start = time.monotonic()
    row["stages"] = []

    def pump(seconds):
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0 and select.select([master], [], [], left)[0]:
            chunk = os.read(master, 65536)
            if not chunk:
                return
            stream.extend(chunk)
            if len(stream) > 131072:
                raise RuntimeError("excess child output")
            surface.emit(chunk)

    def mux(*args):
        return subprocess.check_output([*tmux, *args], text=True, env=env, timeout=2).strip()

    def send(command):
        raw = command.encode() + b"\r"
        if os.write(master, raw) != len(raw):
            raise RuntimeError("short command")

    proc = subprocess.Popen(cmd, cwd=root, env=env, stdin=slave, stdout=slave, stderr=slave,
                            preexec_fn=foreground)
    try:
        if pane:
            while not (root / "started").exists():
                if proc.poll() is not None or time.monotonic() - start > 4:
                    pump(.05)
                    row["description_error"] = b"terminal" in stream
                    raise RuntimeError("no pane")
                time.sleep(.03)
            pump(.15)
            subprocess.run([*tmux, "pipe-pane", "-t", "probe", 'cat > "$HOME/emitted"'],
                           check=True, env=env, timeout=2)
        (root / "start").touch()
        for index, command in enumerate(("", "good", "bad")):
            if command:
                send(command)
            limit = time.monotonic() + 3
            while time.monotonic() < limit:
                pump(.12)
                status = root / "status"
                if status.exists() and len(status.read_text().splitlines()) > index:
                    break
            pump(.18)
            status_codes = [int(x) for x in status.read_text().splitlines()]
            stage = dict(command=command, status=status_codes, ms=round((time.monotonic() - start)*1000),
                         shell=marks((root / "emitted").read_bytes() if pane else stream),
                         host=marks(stream), screen=inspect(root, "screen"), consumer=listing(root))
            row["stages"].append(stage)
            if pane:
                stage["pane_status"] = mux("display-message", "-p", "-t", "probe", "#{pane_command_status}")
            if command:
                stage["selected"] = inspect(root, "last_cmd_output")
        row["navigation"] = []
        if pane:
            mux("copy-mode", "-t", "probe")
            for _ in range(3):
                mux("send-keys", "-t", "probe", "-X", "previous-prompt")
                pump(.08)
                selected = mux("display-message", "-p", "-t", "probe", "#{copy_cursor_line}")
                row["navigation"].append(dict(line=selected,
                    offset=mux("display-message", "-p", "-t", "probe", "#{scroll_position}")))
            mux("send-keys", "-t", "probe", "-X", "cancel")
            pump(.08)
        else:
            for _ in range(3):
                surface.control(root, "action", "scroll_to_prompt", "-1")
                time.sleep(.12)
                row["navigation"].append(dict(screen=inspect(root, "screen"),
                                              selected=inspect(root, "last_visited_cmd_output")))
        send("exit 0")
        limit = time.monotonic() + 3
        while proc.poll() is None and time.monotonic() < limit:
            pump(.05)
        row["exit"] = proc.wait(timeout=.4)
        if pane:
            check = subprocess.run([*tmux, "has-session", "-t", "probe"], env=env, timeout=2,
                                   capture_output=True)
            row["session_absent"] = check.returncode == 1 and (
                b"no server" in check.stderr or b"No such file" in check.stderr)
    finally:
        if proc.poll() is None:
            if pane:
                subprocess.run([*tmux, "kill-session", "-t", "probe"], env=env, timeout=2, capture_output=True)
            proc.kill()
            proc.wait(timeout=2)


def collect(root, path, row, *options):
    with surface.owner(row):
        master, slave = os.openpty()
        try:
            termios.tcsetwinsize(slave, (24, 80))
            trial(root, path, row, slave, master)
        finally:
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    if "--embedded" in sys.argv:
        surface.run("Q15.1", "M15.1d", collect, ("explicit-embedded-pane",))
    elif "--direct" in sys.argv:
        surface.run("Q15.1", "M15.1", collect, MODES)
    else:
        surface.run("Q15.1", "M15.1c", collect, tuple(m + "-pane" for m in MODES))
