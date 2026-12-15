"""M19.3 controlled caller observations for ripgrep and fzf."""
import fcntl
import hashlib
import json
import os
import pty
import re
import select
import subprocess
import tempfile
import termios
import time
import platform
import fcntl
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
RG = Path(subprocess.check_output(["/usr/bin/which", "rg"], text=True).strip()).resolve()
FZF = Path(subprocess.check_output(["/usr/bin/which", "fzf"], text=True).strip()).resolve()
# [LAW:one-source-of-truth] The same synthetic bytes feed every CLI setting case.
FIXTURE = b"MATCH needle\nSAFE_CONTROL\nother text\n"
NO = object()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sgr_codes(data):
    return [m.decode("ascii", "replace") for m in re.findall(rb"\x1b\[([0-9;:]*)m", data)]


def has_color(codes):
    color_params = set(range(30, 38)) | {38, 40, 41, 42, 43, 44, 45, 46, 47, 48, 58} | set(range(90, 98)) | set(range(100, 108))
    return any(any(part.isdigit() and int(part) in color_params for part in code.split(";")) for code in codes)


def base_env(home, term):
    return {"PATH": os.environ["PATH"], "HOME": str(home), "XDG_CONFIG_HOME": str(home / "xdg"),
            "TERM": term, "TERMINFO": "/usr/share/terminfo", "LC_ALL": "C"}


def run_rg(folder, case):
    name, no_color, term, color = case
    folder.mkdir()
    (folder / "input.txt").write_bytes(FIXTURE)
    env = base_env(folder, term)
    if no_color is not NO:
        env["NO_COLOR"] = no_color
    args = [str(RG), "--no-heading", "--line-number", "--passthru", f"--color={color}", "needle", "input.txt"]
    start = time.monotonic_ns()
    # [LAW:effects-at-boundaries] Execute ripgrep only against the private fixture and isolated environment.
    p = subprocess.run(args, cwd=folder, env=env, capture_output=True, timeout=5)
    out = p.stdout
    codes = sgr_codes(out)
    return {"name": name, "version": subprocess.check_output([str(RG), "--version"], text=True).splitlines()[0],
            "binary_sha256": sha(RG), "settings": {"NO_COLOR": None if no_color is NO else no_color,
            "TERM": term, "color_flag": color}, "arguments": ["--no-heading", "--line-number", "--passthru", f"--color={color}"],
            "stdout_hex": out.hex(), "stderr_hex": p.stderr.hex(), "exit": p.returncode,
            "color_sgr": has_color(codes), "sgr_codes": codes, "match_control": b"needle" in out,
            "neighbor_control": b"SAFE_CONTROL" in out, "elapsed_ns": time.monotonic_ns()-start}


def drain(fd, duration, buf):
    end = time.monotonic() + duration
    while time.monotonic() < end:
        ready, _, _ = select.select([fd], [], [], max(0, end-time.monotonic()))
        if not ready:
            return
        try:
            chunk = os.read(fd, 65536)
        except OSError:
            return
        if not chunk:
            return
        buf.extend(chunk)
        if len(buf) > 2_000_000:
            raise RuntimeError("interactive PTY output exceeded cap")


def fzf_wrapper(sock_fd, args_json):
    """Keep the controlling PTY owned while the actual fzf child exits."""
    channel = __import__("socket").socket(fileno=int(sock_fd))
    tty_fd = os.open("/dev/tty", os.O_RDWR)
    before = termios.tcgetattr(tty_fd)
    result = {}
    try:
        child = subprocess.Popen([str(FZF), "--no-multi", *json.loads(args_json)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, env=os.environ.copy())
        child.stdin.write(b"alpha\nbeta\n")
        child.stdin.close()
        time.sleep(.25)
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.terminate()
            try:
                child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait(timeout=1)
            raise TimeoutError("fzf did not finish on synthetic Enter")
        result["stdout_hex"] = child.stdout.read().hex()
        result["stderr_hex"] = child.stderr.read().hex()
        result["exit"] = child.returncode
        after = termios.tcgetattr(tty_fd)
        result["termios_changed_fields"] = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        result["termios_lflag_before"] = before[3]
        result["termios_lflag_after"] = after[3]
        result["termios_pendin_after"] = bool(after[3] & 0x20000000)
        try:
            termios.tcflush(tty_fd, termios.TCIOFLUSH)
        except OSError:
            pass
        termios.tcsetattr(tty_fd, termios.TCSANOW, before)
        result["termios_restored"] = termios.tcgetattr(tty_fd) == before
    except Exception as exc:
        result = {"wrapper_error": type(exc).__name__ + ": " + str(exc)[:180]}
    channel.sendall(json.dumps(result).encode())
    channel.close()
    os.close(tty_fd)


def run_fzf(folder, case):
    name, no_color, term, default_opts, args, reply_policy = case
    env = base_env(folder, term)
    (folder / "fzf-options").write_text("")
    env["FZF_DEFAULT_OPTS_FILE"] = str(folder / "fzf-options")
    if no_color is not NO:
        env["NO_COLOR"] = no_color
    if default_opts is not NO:
        env["FZF_DEFAULT_OPTS"] = default_opts
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (24, 80))
    before = termios.tcgetattr(slave)

    started = time.monotonic_ns()
    parent, child_sock = __import__("socket").socketpair()
    def set_controlling_tty():
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    # [LAW:effects-at-boundaries] A private PTY wrapper owns all terminal input and fzf output.
    wrapper = subprocess.Popen([os.sys.executable, "-I", str(HERE), "--fzf-wrapper",
                                str(child_sock.fileno()), json.dumps(args)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                               start_new_session=True, pass_fds=(slave, child_sock.fileno()),
                               preexec_fn=set_controlling_tty)
    child_sock.close()
    ui = bytearray()
    drain(master, .25, ui)
    queries_seen = b"\x1b[?2004$p" in ui
    response_events = []
    cpr_sent = 0
    mode_sent = False
    settle_deadline = time.monotonic() + .2
    while time.monotonic() < settle_deadline:
        cpr_count = ui.count(b"\x1b[6n")
        while cpr_sent < cpr_count:
            answer = b"\x1b[1;1R"
            os.write(master, answer)
            response_events.append({"query_hex": b"\x1b[6n".hex(), "reply_hex": answer.hex()})
            cpr_sent += 1
        if queries_seen and reply_policy == "reset" and not mode_sent:
            answer = b"\x1b[?2004;2$y"
            os.write(master, answer)
            response_events.append({"query_hex": b"\x1b[?2004$p".hex(), "reply_hex": answer.hex()})
            mode_sent = True
        drain(master, .02, ui)
        queries_seen = b"\x1b[?2004$p" in ui
    if reply_policy == "silence" and queries_seen:
        drain(master, .5, ui)
    rows_deadline = time.monotonic() + 1
    rows_seen_at = None
    while time.monotonic() < rows_deadline:
        if b"alpha" in ui and b"beta" in ui:
            rows_seen_at = time.monotonic_ns()
            break
        drain(master, .05, ui)
    os.write(master, b"\r")
    deadline = time.monotonic() + 5
    while wrapper.poll() is None and time.monotonic() < deadline:
        drain(master, .05, ui)
    if wrapper.poll() is None:
        wrapper.terminate()
        try:
            wrapper.wait(timeout=1)
        except subprocess.TimeoutExpired:
            wrapper.kill(); wrapper.wait(timeout=1)
        raise TimeoutError("PTY wrapper did not finish")
    drain(master, .1, ui)
    metadata = json.loads(parent.recv(65536))
    parent.close()
    wrapper.stdout.read(); wrapper.stderr.read()
    os.close(master); os.close(slave)
    codes = sgr_codes(bytes(ui))
    queries = re.findall(rb"\x1b\[\?(\d+)\$p", bytes(ui))
    stdout = bytes.fromhex(metadata.get("stdout_hex", ""))
    return {"name": name, "version": subprocess.check_output([str(FZF), "--version"], text=True).strip(),
            "binary_sha256": sha(FZF), "settings": {"NO_COLOR": None if no_color is NO else no_color,
            "TERM": term, "FZF_DEFAULT_OPTS": None if default_opts is NO else default_opts,
            "FZF_DEFAULT_OPTS_FILE": "empty private file"}, "arguments": ["--no-multi", *args],
            "pty_output_hex": bytes(ui).hex(), "stdout_hex": stdout.hex(), "stderr_hex": metadata.get("stderr_hex", ""),
            "color_sgr": has_color(codes), "sgr_codes": codes, "decrqm_queries": [q.decode() for q in queries],
            "response_policy": reply_policy, "terminal_responses_sent": response_events,
            "query_observed": queries_seen, "cpr_query_count": ui.count(b"\x1b[6n"),
            "screen_control": b"alpha" in ui and b"beta" in ui,
            "rows_seen_before_enter": rows_seen_at is not None,
            "selected": stdout.decode("utf-8", "replace").strip(), "exit": metadata.get("exit"),
            "wrapper_error": metadata.get("wrapper_error"),
            "termios_changed_fields": metadata.get("termios_changed_fields"),
            "termios_pendin_after": metadata.get("termios_pendin_after"),
            "termios_restored": metadata.get("termios_restored"),
            "elapsed_ns": time.monotonic_ns()-started}


def collect():
    rg_cases = [("auto-absent", NO, "xterm-256color", "auto"),
                ("auto-empty", "", "xterm-256color", "auto"),
                ("auto-zero", "0", "xterm-256color", "auto"),
                ("auto-one", "1", "xterm-256color", "auto"),
                ("auto-stale-dumb", NO, "dumb", "auto"),
                ("always-over-no-color", "1", "xterm-256color", "always"),
                ("never-explicit", NO, "xterm-256color", "never"),
                ("always-stale-dumb", NO, "dumb", "always")]
    color_spec = "--color=fg:green,hl:red,prompt:blue,info:yellow"
    fzf_cases = [("default-absent", NO, "xterm-256color", NO, [], "reset"),
                 ("default-empty", "", "xterm-256color", NO, [], "reset"),
                 ("default-zero", "0", "xterm-256color", NO, [], "reset"),
                 ("default-one", "1", "xterm-256color", NO, [], "reset"),
                 ("default-stale-dumb", NO, "dumb", NO, [], "reset"),
                 ("forced-default", NO, "xterm-256color", color_spec, [], "reset"),
                 ("forced-default-denied", NO, "xterm-256color", color_spec, ["--no-color"], "reset"),
                 ("forced-stale-dumb", NO, "dumb", color_spec, [], "reset"),
                 ("silent-query", NO, "xterm-256color", NO, [], "silence")]
    rg_results, fzf_results = [], []
    with tempfile.TemporaryDirectory(prefix="pol-") as tmp:
        home = Path(tmp)
        for case in rg_cases:
            rg_results.append(run_rg(home / case[0], case))
        for case in fzf_cases:
            folder = home / case[0]; folder.mkdir()
            fzf_results.append(run_fzf(folder, case))
    return {"evidence": "E29", "question": "Q19.1", "method": "M19.8", "utc": datetime.now(timezone.utc).isoformat(),
            "recorder_sha256": sha(HERE), "provenance": {"platform": platform.system()+" "+platform.release()+" "+platform.machine(),
            "python": platform.python_version(), "rg_path_redacted": True, "fzf_path_redacted": True},
            "controls": {"synthetic_only": True, "rg_fixture_sha256": hashlib.sha256(FIXTURE).hexdigest(),
            "fzf_rows": ["alpha", "beta"], "fzf_size": [80, 24], "private_home": True,
            "no_user_configuration": True, "no_terminal_responses": False,
            "terminal_response_policy": "observed CPRs answered; mode report reset except silent-query"},
            "cli": rg_results, "interactive": fzf_results}


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "--fzf-wrapper":
        fzf_wrapper(sys.argv[2], sys.argv[3])
    else:
        print(json.dumps(collect(), indent=2))
