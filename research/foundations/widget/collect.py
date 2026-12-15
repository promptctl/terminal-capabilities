"""Record the real zsh ZLE/fzf handoff on a disposable foreground PTY."""
import fcntl
import hashlib
import json
import os
import platform
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
ENGINE = HERE.with_name("engine.mjs")
DISPLAY = HERE.parents[2] / "display"
ENGINE_PACKAGE = DISPLAY / "node_modules" / "@xterm" / "headless" / "package.json"
PASTE = b"A\x01B"
CANDIDATES = b"alpha\nbvolt\nbravo\n"
PROMPT = "R114>"
MODE_QUERY = b"\x1b[?2004$p"
MODE_REPLY_EXACT = (b"\x1b[?2004;0$y", b"\x1b[?2004;1$y", b"\x1b[?2004;2$y")
MODE_COMMAND = re.compile(rb"\x1b\[\?(2004|25|47|1047|1049)([hl])")

SETUP = r'''function r114_pick() { local result picker_status; local -a fields; result=$(printf '%s\n' alpha bvolt bravo | fzf --height=10 --print-query --no-multi); picker_status=$?; print -rn -- "$picker_status" > "$HOME/fzf-status"; if (( picker_status == 0 )); then fields=("${(@f)result}"); print -rn -- "${fields[-1]}" > "$HOME/selected.bin"; LBUFFER+="${fields[-1]}"; fi; }; zle -N r114_pick; bindkey '^G' r114_pick; function r114_accept() { print -rn -- "$BUFFER" > "$HOME/accepted.bin"; BUFFER=''; zle .accept-line; }; zle -N r114_accept; bindkey '^M' r114_accept; print -rn -- ready > "$HOME/setup-complete"'''.replace("\n", " ")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def termios_state(fd):
    attrs = termios.tcgetattr(fd)
    *flags, chars = attrs
    return {
        "iflag": flags[0], "oflag": flags[1], "cflag": flags[2], "lflag": flags[3],
        "ispeed": flags[4], "ospeed": flags[5],
        "cc_hex": [bytes((c if isinstance(c, int) else c[0],)).hex() for c in chars],
    }


def exact_write(fd, data):
    offset = 0
    while offset < len(data):
        count = os.write(fd, data[offset:])
        if count <= 0:
            raise RuntimeError("PTY write failed")
        offset += count


class Engine:
    def __init__(self, record):
        self.proc = subprocess.Popen(
            ["node", str(ENGINE)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, bufsize=1, cwd=DISPLAY,
        )
        self.record = record
        self.state = None
        self.request({"kind": "start"})

    def request(self, command):
        self.proc.stdin.write(json.dumps(command) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("xterm.js observer exited")
        value = json.loads(line)
        if "error" in value:
            raise RuntimeError(value["error"])
        self.state = value
        return value

    def write(self, data):
        return self.request({"kind": "write", "hex": data.hex()})

    def paste(self, data):
        return self.request({"kind": "paste", "text": data.hex()})

    def close(self):
        if self.proc.stdin and not self.proc.stdin.closed:
            self.proc.stdin.close()
        status = self.proc.wait(timeout=5)
        return status


def output_text(state):
    return "\n".join(state["rows"])


def mode_commands(data):
    return [{"mode": int(m.group(1)), "action": "set" if m.group(2) == b"h" else "reset"}
            for m in MODE_COMMAND.finditer(data)]


def replies_split(replies, treatment):
    generated = b"".join(bytes.fromhex(item) for item in replies)
    sent = generated
    withheld = b""
    if treatment == "withhold":
        for value in MODE_REPLY_EXACT:
            if value in sent:
                withheld += value
                sent = sent.replace(value, b"", 1)
    return generated, sent, withheld


def wait_for(master, engine, case, phase, predicate, treatment, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = engine.state
        if state and predicate(state):
            return state
        ready, _, _ = select.select([master], [], [], min(0.05, deadline - time.monotonic()))
        if not ready:
            continue
        try:
            block = os.read(master, 8192)
        except OSError as error:
            raise RuntimeError(f"PTY read failed during {phase}: {error}") from error
        if not block:
            raise RuntimeError(f"PTY closed during {phase}")
        state = engine.write(block)
        case["output_hex"] += block.hex()
        case["events"].append({
            "ns": time.monotonic_ns() - case["started_ns"], "kind": "output", "phase": phase,
            "hex": block.hex(), "mode_commands": mode_commands(block), "screen": state["rows"],
            "engine": {k: state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")},
            "replies_generated": state["replies"],
        })
        generated, sent, withheld = replies_split(state["replies"], treatment)
        if generated:
            if sent:
                exact_write(master, sent)
            case["events"].append({
                "ns": time.monotonic_ns() - case["started_ns"], "kind": "terminal_reply",
                "phase": phase, "generated_hex": generated.hex(), "sent_hex": sent.hex(),
                "withheld_hex": withheld.hex(),
            })
        if predicate(state):
            return state
    raise TimeoutError(f"Missing expected screen during {phase}")


def pump(master, engine, case, phase, treatment, duration=0.1):
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        ready, _, _ = select.select([master], [], [], min(0.03, deadline - time.monotonic()))
        if not ready:
            continue
        try:
            block = os.read(master, 8192)
        except OSError:
            break
        if not block:
            break
        state = engine.write(block)
        case["output_hex"] += block.hex()
        case["events"].append({
            "ns": time.monotonic_ns() - case["started_ns"], "kind": "output", "phase": phase,
            "hex": block.hex(), "mode_commands": mode_commands(block), "screen": state["rows"],
            "engine": {k: state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")},
            "replies_generated": state["replies"],
        })
        generated, sent, withheld = replies_split(state["replies"], treatment)
        if generated:
            if sent:
                exact_write(master, sent)
            case["events"].append({
                "ns": time.monotonic_ns() - case["started_ns"], "kind": "terminal_reply",
                "phase": phase, "generated_hex": generated.hex(), "sent_hex": sent.hex(),
                "withheld_hex": withheld.hex(),
            })


def send_key(master, case, phase, label, data):
    exact_write(master, data)
    case["events"].append({"ns": time.monotonic_ns() - case["started_ns"], "kind": "key",
                           "phase": phase, "label": label, "hex": data.hex()})


def send_paste(master, engine, case, phase, text):
    state = engine.state
    encoded = bytes.fromhex(engine.paste(text)["encoded"])
    exact_write(master, encoded)
    case["events"].append({
        "ns": time.monotonic_ns() - case["started_ns"], "kind": "paste", "phase": phase,
        "text_hex": text.hex(), "mode_before": state["bracketed_paste"], "encoded_hex": encoded.hex(),
    })
    return encoded


def is_prompt(state):
    text = output_text(state)
    return PROMPT in text and state["buffer"] == "normal"


def is_fzf(state, query=None, candidates=("alpha", "bvolt", "bravo")):
    text = output_text(state)
    if state["buffer"] != "alternate" and "fzf" not in text.lower():
        return False
    if query is not None and not any(line.lstrip().startswith("> " + query) for line in state["rows"]):
        return False
    return all(name in text for name in candidates)


def fzf_query_answered(case):
    query_seen = any(e["kind"] == "output" and e["phase"] == "fzf-query"
                     and MODE_QUERY in bytes.fromhex(e["hex"]) for e in case["events"])
    response_seen = any(e["kind"] == "terminal_reply" and e["phase"] == "fzf-query"
                        and any(value in bytes.fromhex(e["generated_hex"]) for value in MODE_REPLY_EXACT)
                        for e in case["events"])
    return query_seen and response_seen


def configure(master, engine, case, treatment, home):
    wait_for(master, engine, case, "shell-start", is_prompt, treatment)
    baseline_hex = bytes.fromhex(case["output_hex"])
    case["natural_silence_baseline"] = {
        "mode_query_count": baseline_hex.count(MODE_QUERY),
        "mode_report_count": sum(sum(bytes.fromhex(e["generated_hex"]).count(value)
                                      for value in MODE_REPLY_EXACT)
                                  for e in case["events"] if e["kind"] == "terminal_reply"
                                  and e["phase"] == "shell-start"),
        "interpretation": "no query and no report before the widget" if MODE_QUERY not in baseline_hex
                         else "query observed; not a natural-silence baseline",
    }
    send_key(master, case, "setup", "widget definition", SETUP.encode())
    send_key(master, case, "setup", "run setup", b"\r")
    deadline = time.monotonic() + 5
    ready_file = home / "setup-complete"
    while not ready_file.exists() and time.monotonic() < deadline:
        pump(master, engine, case, "setup", treatment, 0.05)
    if not ready_file.exists():
        raise TimeoutError("ZLE widget setup did not finish")
    wait_for(master, engine, case, "setup-prompt", is_prompt, treatment)
    case["termios_before_widget"] = termios_state(case["slave"])
    case["engine_before_widget"] = {k: engine.state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")}


def spawn_zsh(zsh, wrapper_dir, home):
    master, slave = os.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    initial = termios_state(slave)
    pid = os.fork()
    if pid == 0:
        try:
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            for fd in (0, 1, 2):
                os.dup2(slave, fd)
            if slave > 2:
                os.close(slave)
            os.close(master)
            env = {
                "HOME": str(home), "ZDOTDIR": str(home), "TERM": "xterm-256color",
                "LANG": "en_US.UTF-8", "LC_CTYPE": "en_US.UTF-8",
                "PATH": str(wrapper_dir) + ":/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                "PS1": PROMPT + " ", "R114_SYNTHETIC": "1",
            }
            os.execve(zsh, [zsh, "-f", "-i"], env)
        except BaseException:
            os._exit(127)
    return pid, master, slave, initial


def signal_status(pid):
    result, status = os.waitpid(pid, os.WNOHANG)
    return os.waitstatus_to_exitcode(status) if result else None


def wait_pid(pid, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = signal_status(pid)
        if value is not None:
            return value
        time.sleep(0.01)
    raise TimeoutError("zsh did not exit")


def cleanup(pid, master, slave, already_reaped=False):
    if already_reaped:
        os.close(master)
        os.close(slave)
        return None
    status = signal_status(pid)
    if status is None:
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            status = wait_pid(pid, 2)
        except TimeoutError:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            status = wait_pid(pid, 2)
    os.close(master)
    os.close(slave)
    return status


def wait_for_exit(pid, master, engine, case, phase, treatment, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = signal_status(pid)
        if status is not None:
            return status
        ready, _, _ = select.select([master], [], [], 0.02)
        if not ready:
            continue
        block = os.read(master, 8192)
        if not block:
            continue
        state = engine.write(block)
        case["output_hex"] += block.hex()
        case["events"].append({"ns": time.monotonic_ns() - case["started_ns"],
                               "kind": "output", "phase": phase, "hex": block.hex(),
                               "mode_commands": mode_commands(block), "screen": state["rows"],
                               "engine": {k: state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")},
                               "replies_generated": state["replies"]})
        generated, sent, withheld = replies_split(state["replies"], treatment)
        if generated and sent:
            exact_write(master, sent)
        if generated:
            case["events"].append({"ns": time.monotonic_ns() - case["started_ns"],
                                   "kind": "terminal_reply", "phase": phase,
                                   "generated_hex": generated.hex(), "sent_hex": sent.hex(),
                                   "withheld_hex": withheld.hex()})
    raise TimeoutError("zsh did not exit after controlled exit command")


def make_wrapper(directory, fzf, pid_file):
    wrapper = Path(directory) / "fzf"
    wrapper.write_text("#!/bin/sh\nprintf '%s\\n' \"$$\" > " + repr(str(pid_file)) + "\nexec " + repr(str(fzf)) + " \"$@\"\n")
    wrapper.chmod(0o700)


def run_case(spec, zsh, fzf, engine, record):
    case = {
        "id": spec["id"], "picker_outcome": spec["outcome"],
        "report_treatment": spec["treatment"], "events": [], "output_hex": "",
    }
    case["started_ns"] = time.monotonic_ns()
    record["cases"].append(case)
    with tempfile.TemporaryDirectory(prefix="r114-") as temporary:
        home = Path(temporary) / "home"
        wrapper_dir = Path(temporary) / "bin"
        home.mkdir()
        wrapper_dir.mkdir()
        pid_file = Path(temporary) / "fzf.pid"
        make_wrapper(wrapper_dir, fzf, pid_file)
        pid, master, slave, initial = spawn_zsh(zsh, wrapper_dir, home)
        case["termios_initial"] = initial
        case["slave"] = slave
        try:
            configure(master, engine, case, spec["treatment"], home)
            if not case["engine_before_widget"]["bracketed_paste"]:
                raise RuntimeError("ZLE did not establish bracketed paste before widget entry")
            send_key(master, case, "widget-entry", "prefix", b"prefix")
            send_key(master, case, "widget-entry", "invoke ZLE widget", b"\x07")
            wait_for(master, engine, case, "fzf", lambda state: is_fzf(state), spec["treatment"])
            case["termios_fzf"] = termios_state(slave)
            case["engine_fzf_entry"] = {k: engine.state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")}
            wait_for(master, engine, case, "fzf-query", lambda _state: fzf_query_answered(case),
                     spec["treatment"])

            if spec["outcome"] == "accept":
                send_key(master, case, "fzf", "type b", b"b")
                wait_for(master, engine, case, "fzf-filter-b",
                         lambda state: is_fzf(state, "b", ("bvolt", "bravo")), spec["treatment"])
                if spec.get("omit_paste"):
                    send_key(master, case, "fzf", "type v without required paste", b"v")
                    wait_for(master, engine, case, "fzf-filter-bv",
                             lambda state: is_fzf(state, "bv", ("bvolt",)), spec["treatment"])
                else:
                    send_paste(master, engine, case, "fzf", b"ra")
                    wait_for(master, engine, case, "fzf-filter-bra",
                             lambda state: is_fzf(state, "bra", ("bravo",)), spec["treatment"])
                    send_key(master, case, "fzf", "type v", b"v")
                    wait_for(master, engine, case, "fzf-filter-brav",
                             lambda state: is_fzf(state, "brav", ("bravo",)), spec["treatment"])
                send_key(master, case, "fzf", "accept picker", b"\r")
            elif spec["outcome"] == "cancel":
                send_key(master, case, "fzf", "cancel picker", b"\x1b")
            elif spec["outcome"] == "interrupt":
                send_key(master, case, "fzf", "type b before interrupt", b"b")
                wait_for(master, engine, case, "fzf-filter-b",
                         lambda state: is_fzf(state, "b", ("bvolt", "bravo")), spec["treatment"])
                fzf_pid = int(pid_file.read_text().strip())
                os.kill(fzf_pid, signal.SIGINT)
                case["events"].append({"ns": time.monotonic_ns() - case["started_ns"],
                                       "kind": "signal", "phase": "fzf", "signal": "SIGINT",
                                       "target": "foreground fzf process"})
            else:
                raise ValueError("Unknown picker outcome")

            wait_for(master, engine, case, "zle-resume", is_prompt, spec["treatment"])
            pump(master, engine, case, "zle-resume-drain", spec["treatment"], 0.15)
            case["termios_after_picker"] = termios_state(slave)
            case["engine_after_picker"] = {k: engine.state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")}
            case["cursor_restored_by_picker"] = (
                case["engine_before_widget"]["cursor_hidden"] == case["engine_after_picker"]["cursor_hidden"]
                and case["engine_before_widget"]["buffer"] == case["engine_after_picker"]["buffer"]
            )
            status_path = home / "fzf-status"
            selected_path = home / "selected.bin"
            case["fzf_status"] = status_path.read_text() if status_path.exists() else "missing"
            case["selected_hex"] = selected_path.read_bytes().hex() if selected_path.exists() else ""
            case["termios_returned_to_zle"] = case["termios_before_widget"] == case["termios_after_picker"]
            case["paste_before"] = engine.state["bracketed_paste"]
            send_paste(master, engine, case, "zle-resumed", PASTE)
            pump(master, engine, case, "zle-paste-observation", spec["treatment"], 0.1)
            case["termios_after_paste"] = termios_state(slave)
            case["engine_before_accept"] = {k: engine.state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")}
            send_key(master, case, "zle-resumed", "capture accepted line without executing it", b"\r")
            accepted_path = home / "accepted.bin"
            deadline = time.monotonic() + 5
            while not accepted_path.exists() and time.monotonic() < deadline:
                pump(master, engine, case, "zle-accept", spec["treatment"], 0.05)
            if not accepted_path.exists():
                raise RuntimeError("ZLE accept hook did not write the accepted buffer")
            wait_for(master, engine, case, "zle-accept-prompt", is_prompt, spec["treatment"])
            case["accepted_hex"] = accepted_path.read_bytes().hex()
            case["termios_before_exit"] = termios_state(slave)
            case["termios_before_fixture_reset"] = case["termios_before_exit"]
            case["engine_before_exit"] = {k: engine.state[k] for k in ("bracketed_paste", "cursor_hidden", "buffer", "grid")}
            send_key(master, case, "cleanup", "EOF on empty prompt", b"\x04")
            case["shell_exit"] = wait_for_exit(pid, master, engine, case, "shell-exit", spec["treatment"])
            pump(master, engine, case, "shell-exit-drain", spec["treatment"], 0.1)
        except TimeoutError as error:
            case["failure"] = "timeout"
            case["failure_detail"] = str(error)
            raise
        finally:
            cleanup_status = cleanup(pid, master, slave, already_reaped=case.get("shell_exit") is not None)
            if case.get("shell_exit") is None:
                case["shell_exit"] = cleanup_status
        case["termios_after_owner_exit"] = "unreadable after controlling session exit"
        case["terminal_mode_commands"] = [
            {"phase": event["phase"], **command}
            for event in case["events"] if event["kind"] == "output"
            for command in event["mode_commands"]
        ]
        case["natural_silence_baseline"]["query_count"] = baseline_queries(case)
        case.pop("started_ns")
        case.pop("slave")
    return case


def baseline_queries(case):
    return sum(bytes.fromhex(event["hex"]).count(MODE_QUERY)
               for event in case["events"] if event["kind"] == "output"
               and event["phase"] == "shell-start")


def collect():
    zsh = shutil.which("zsh")
    fzf = shutil.which("fzf")
    if not zsh or not fzf:
        raise FileNotFoundError("This host needs installed zsh and fzf")
    zsh_path = Path(zsh).resolve(strict=True)
    fzf_path = Path(fzf).resolve(strict=True)
    record = {
        "question": "Q14.1", "method": "M14.1", "utc": datetime.now(timezone.utc).isoformat(),
        "recorder_sha256": sha256(HERE), "engine_sha256": sha256(ENGINE),
        "engine_package_sha256": sha256(ENGINE_PACKAGE), "system": platform.system(),
        "release": platform.release(), "arch": platform.machine(),
        "python": platform.python_version(), "node": subprocess.check_output(["node", "--version"], text=True).strip(),
        "zsh": subprocess.check_output([zsh_path, "--version"], text=True).strip(), "zsh_sha256": sha256(zsh_path),
        "fzf": subprocess.check_output([fzf_path, "--version"], text=True).strip(), "fzf_sha256": sha256(fzf_path),
        "engine": subprocess.check_output(["node", "-e", "console.log(require('./node_modules/@xterm/headless/package.json').version)"], cwd=DISPLAY, text=True).strip(),
        "geometry": [80, 24], "term": "xterm-256color", "synthetic_only": True, "cases": [],
    }
    specs = [
        {"id": "accept-forward", "outcome": "accept", "treatment": "forward"},
        {"id": "cancel-forward", "outcome": "cancel", "treatment": "forward"},
        {"id": "interrupt-forward", "outcome": "interrupt", "treatment": "forward"},
        {"id": "accept-withhold", "outcome": "accept", "treatment": "withhold"},
        {"id": "cancel-withhold", "outcome": "cancel", "treatment": "withhold"},
        {"id": "interrupt-withhold", "outcome": "interrupt", "treatment": "withhold"},
        {"id": "omit-required-paste", "outcome": "accept", "treatment": "forward", "omit_paste": True},
    ]
    engine = Engine(record)
    try:
        for spec in specs:
            engine.request({"kind": "start"})
            run_case(spec, zsh_path, fzf_path, engine, record)
    except BaseException as error:
        record["failure"] = type(error).__name__
        record["failure_detail"] = str(error)
        failed = HERE.parent / "failed"
        failed.mkdir(exist_ok=True)
        name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + (record["cases"][-1]["id"] if record["cases"] else "setup") + ".json"
        (failed / name).write_text(json.dumps(record, indent=2) + "\n")
        raise
    finally:
        record["engine_exit"] = engine.close()
    return record


if __name__ == "__main__":
    try:
        result = collect()
    except BaseException as error:
        failure = {"question": "Q14.1", "method": "M14.1", "utc": datetime.now(timezone.utc).isoformat(),
                   "recorder_sha256": sha256(HERE), "failure": type(error).__name__,
                   "failure_detail": str(error), "synthetic_only": True}
        failed = HERE.parent / "failed"
        failed.mkdir(exist_ok=True)
        (failed / (datetime.now(timezone.utc).strftime("P14a-%Y%m%dT%H%M%S.json"))).write_text(
            json.dumps(failure, indent=2) + "\n")
        print(json.dumps(failure, indent=2))
        raise
    (HERE.parent / "E30.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Recorded {len(result['cases'])} cases in {HERE.parent / 'E30.json'}")
