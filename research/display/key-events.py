"""Capture public Ink key events and Kitty's raw keyboard bytes on private PTYs."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
import tty

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "foundations"))
import surface

WINDOW_NS = 350_000_000
EVENTS = {
    "plain_x": ("x", b"x"), "escape": ("esc", b"\x1b"),
    "ctrl_c": ("ctrl+c", b"\x03"), "altgr_e": ("altgr+e", "€".encode()),
    "shifted_punctuation": ("shift+1", b"!"), "repeat_a": ("a a", b"aa"),
}
MODES = {
    "legacy": (b"", b""),
    "modifyOtherKeys": (b"\x1b[>4;2m", b"\x1b[>4;0m"),
    "csi_u": (b"\x1b[>1u", b"\x1b[<u"),
    "kitty_events": (b"\x1b[>3u", b"\x1b[<u"),
}


def stamp():
    return time.monotonic_ns()


def write_fd(fd, data):
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]


def read_window(fd, duration):
    deadline = time.monotonic() + duration
    chunks = []
    while (left := deadline - time.monotonic()) > 0:
        if not select.select([fd], [], [], left)[0]:
            break
        part = os.read(fd, 4096)
        if not part:
            break
        chunks.append((stamp(), part))
    return chunks


def query_terminal(fd, request, label, timeout=.35):
    begin = stamp()
    write_fd(fd, request)
    chunks = read_window(fd, timeout)
    return {"label": label, "sent_hex": request.hex(), "sent_ns": begin,
            "reply_hex": b"".join(data for _, data in chunks).hex(),
            "reads": [[ns, data.hex()] for ns, data in chunks], "finished_ns": stamp()}


def callback_events(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def pump(master, duration, output, ordered):
    deadline = time.monotonic() + duration
    while (left := deadline - time.monotonic()) > 0:
        if not select.select([master], [], [], left)[0]:
            break
        data = os.read(master, 32768)
        if not data:
            break
        ns = stamp()
        output.extend(data)
        ordered.append([ns, "app-output", data.hex()])
        write_fd(1, data)


def attempt(root, master, input_fd, app_path, output, ordered, event, source="kitty-send-key-synthetic",
            drop_hex=None):
    key_spec, injection = EVENTS[event]
    before = len(callback_events(app_path))
    started = stamp()
    command_result = "returned"
    try:
        if source == "kitty-send-key-synthetic":
            surface.control(root, "send-key", *key_spec.split())
        else:
            escaped = "".join(chr(byte) if 0x20 <= byte < 0x7f and byte not in (0x5c, 0x27)
                               else f"\\x{byte:02x}" for byte in injection)
            surface.control(root, "send-text", escaped)
    except subprocess.CalledProcessError as error:
        command_result = "failed:" + type(error).__name__
    chunks = read_window(input_fd, WINDOW_NS / 1e9)
    raw = b"".join(data for _, data in chunks)
    passed, dropped = raw, b""
    if drop_hex:
        target = bytes.fromhex(drop_hex)
        if target and target in raw:
            passed = raw.replace(target, b"", 1)
            dropped = target
    if passed:
        write_fd(master, passed)
    pump(master, .08, output, ordered)
    after = callback_events(app_path)
    row = {"event": event, "key_spec": key_spec, "source": source, "command_result": command_result,
           "start_ns": started, "finished_ns": stamp(), "reads": [[ns, data.hex()] for ns, data in chunks],
           "raw_hex": raw.hex(), "forwarded_hex": passed.hex(), "dropped_hex": dropped.hex(),
           "callbacks_before": before, "callbacks_after": len(after), "callbacks": after[before:]}
    ordered.append([row["finished_ns"], "input-attempt", event + ":" + source + ":" + raw.hex()])
    return row


def spawn_app(root, route, app_dir):
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (24, 80))
    stderr_path = root / "app.stderr"
    report_name = "public-report.json"

    def session():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
        os.tcsetpgrp(0, os.getpgrp())

    error_file = stderr_path.open("wb")
    env = {"TERM": "xterm-kitty", "HOME": str(root), "PATH": "/opt/homebrew/bin:/usr/bin:/bin",
           "LANG": "en_US.UTF-8", "CI": ""}
    child = subprocess.Popen(["node", str(app_dir / "key-events-app.mjs"), str(root), report_name],
                             stdin=slave, stdout=slave, stderr=error_file, env=env, cwd=app_dir,
                             preexec_fn=session)
    os.close(slave)
    return child, master, error_file, stderr_path, report_name


def child(root, route, app_dir):
    row = {"route": route, "app_version": "ink 8.0.0 / react 19.3.1", "grid": [80, 24],
           "source_types": ["kitty-send-key-synthetic", "kitty-send-text-injected"], "physical_input_attempted": False,
           "events": {}, "modes": {}, "lifecycle": {}}
    original = termios.tcgetattr(0)
    output = bytearray()
    ordered = []
    proc = None
    master = None
    error_file = None
    try:
        tty.setraw(0, termios.TCSANOW)
        row["termios_initial"] = {"iflag": original[0], "oflag": original[1], "cflag": original[2],
                                  "lflag": original[3]}
        row["warmup"] = query_terminal(0, b"\x1b[3;7H\x1b[6n", "cursor", 1.0)
        if row["warmup"]["reply_hex"] != b"\x1b[3;7R".hex():
            raise RuntimeError("cursor startup control failed")
        surface.emit(b"\x1b[2J\x1b[3;1HPRIMARY-E61")
        row["primary_before"] = surface.control(root, "get-text", "--extent", "screen")
        proc, master, error_file, stderr_path, report_name = spawn_app(root, route, app_dir)
        deadline = time.monotonic() + 5
        while b"KEY EVENTS E61" not in output and time.monotonic() < deadline:
            pump(master, .05, output, ordered)
            if proc.poll() is not None:
                raise RuntimeError("Ink child exited before ready")
        row["app_ready"] = b"KEY EVENTS E61" in output
        if not row["app_ready"]:
            raise RuntimeError("Ink ready frame missing")
        row["alternate_before"] = surface.control(root, "get-text", "--extent", "screen")
        row["query_only"] = query_terminal(0, b"\x1b[?u", "query-without-enable")
        row["query_only_after"] = query_terminal(0, b"\x1b[?u", "query-only-state-after")
        row["events"]["legacy_control"] = attempt(root, master, 0, root / "public-events.jsonl", output,
                                                       ordered, "plain_x")
        row["query_only_unchanged"] = row["query_only"]["reply_hex"] == row["query_only_after"]["reply_hex"]
        for name, (enable, reset) in MODES.items():
            mode = {"enable_hex": enable.hex(), "reset_hex": reset.hex(),
                    "before": query_terminal(0, b"\x1b[?u", name + "-before")}
            if name == "modifyOtherKeys":
                mode["modify_before"] = query_terminal(0, b"\x1b[?4$p", "modify-before")
            if enable:
                surface.emit(enable)
            mode["after_enable"] = query_terminal(0, b"\x1b[?u", name + "-after-enable")
            if name == "modifyOtherKeys":
                mode["modify_after_enable"] = query_terminal(0, b"\x1b[?4$p", "modify-after-enable")
            mode["events"] = {}
            for event in EVENTS:
                observed = attempt(root, master, 0, root / "public-events.jsonl", output, ordered, event)
                if not observed["raw_hex"]:
                    observed["injected_control"] = attempt(root, master, 0, root / "public-events.jsonl",
                                                              output, ordered, event, "kitty-send-text-injected")
                mode["events"][event] = observed
            if name == "kitty_events":
                ctrl = mode["events"]["ctrl_c"]["raw_hex"]
                release = next((frame for frame in re.findall(r"(?:1b5b[0-9a-f]+u)", ctrl)
                                if frame.endswith("3a3375")), "")
                mode["drop_proxy"] = {"attempted": bool(release), "target_release_hex": release}
                if release:
                    mode["drop_proxy"]["control"] = attempt(root, master, 0, root / "public-events.jsonl",
                                                                 output, ordered, "ctrl_c")
                    mode["drop_proxy"]["dropped_trial"] = attempt(root, master, 0,
                        root / "public-events.jsonl", output, ordered, "ctrl_c", drop_hex=release)
                    mode["drop_proxy"]["injected_release_control"] = self_inject_release(
                        root, master, 0, root / "public-events.jsonl", output, ordered, release)
            if reset:
                surface.emit(reset)
            mode["after_reset"] = query_terminal(0, b"\x1b[?u", name + "-after-reset")
            if name == "modifyOtherKeys":
                mode["modify_after_reset"] = query_terminal(0, b"\x1b[?4$p", "modify-after-reset")
            row["modes"][name] = mode
        # Suspend/resume and cancellation are exercised on the original primary screen.
        surface.emit(b"\x1b[>3u")
        row["lifecycle"]["before_suspend_mode"] = query_terminal(0, b"\x1b[?u", "lifecycle-before-suspend")
        row["lifecycle"]["suspend_key"] = send_key_raw(root, master, 0, root / "public-events.jsonl",
                                                          output, ordered, "ctrl+z", "suspend")
        row["lifecycle"]["suspended"] = wait_file(root / "suspended", master, output, ordered, 2.0)
        row["lifecycle"]["screen_during_suspend"] = surface.control(root, "get-text", "--extent", "screen")
        row["lifecycle"]["mode_during_suspend"] = query_terminal(0, b"\x1b[?u", "mode-during-suspend")
        (root / "resume").touch()
        row["lifecycle"]["resumed"] = wait_file(root / "resumed", master, output, ordered, 2.0)
        row["lifecycle"]["screen_after_resume"] = surface.control(root, "get-text", "--extent", "screen")
        row["lifecycle"]["mode_after_resume"] = query_terminal(0, b"\x1b[?u", "mode-after-resume")
        (root / "cancel").touch()
        row["lifecycle"]["cancel_key"] = send_key_raw(root, master, 0, root / "public-events.jsonl",
                                                          output, ordered, "esc", "cancel")
        deadline = time.monotonic() + 3
        while proc.poll() is None and time.monotonic() < deadline:
            pump(master, .05, output, ordered)
        row["app_exit"] = proc.wait(timeout=.5)
        pump(master, .08, output, ordered)
        report_path = root / report_name
        row["public_events"] = json.loads(report_path.read_bytes())["events"] if report_path.exists() else []
        error_file.flush()
        row["stderr_hex"] = stderr_path.read_bytes().hex()
        row["mode_after_exit"] = query_terminal(0, b"\x1b[?u", "mode-after-exit")
        row["primary_after"] = surface.control(root, "get-text", "--extent", "screen")
        row["ordered_io"] = ordered
        row["writer_sha256"] = hashlib.sha256(output).hexdigest()
        row["restored_screen"] = "PRIMARY-E61" in row["primary_after"]
    except BaseException as error:
        row["failure"] = type(error).__name__
        row["control"] = str(error)[:160]
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=2)
            row["app_killed"] = True
        if master is not None:
            os.close(master)
        if error_file is not None:
            error_file.close()
        try:
            surface.emit(b"\x1b[<u\x1b[>4;0m\x1b[?1049l\x1b[0m\x1b[?25h")
        except OSError:
            pass
        termios.tcsetattr(0, termios.TCSANOW, original)
        row["termios_restored"] = termios.tcgetattr(0) == original
        # No flush is performed before the next reader takes the same PTY.
        try:
            successor = subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), "--next"],
                                         stdin=0, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            surface.control(root, "send-text", "NEXT\\n")
            data, err = successor.communicate(timeout=2)
            row["successor_hex"] = data.decode().strip() if not err and successor.returncode == 0 else ""
            row["successor_ok"] = row["successor_hex"] == b"NEXT\n".hex()
        except BaseException as error:
            row["successor_ok"] = False
            row["successor_failure"] = type(error).__name__
        (root / "sample").write_text(json.dumps(row, ensure_ascii=False))


def self_inject_release(root, master, input_fd, app_path, output, ordered, release_hex):
    row = send_raw(root, master, input_fd, app_path, output, ordered, bytes.fromhex(release_hex), "injected-release")
    return row


def send_raw(root, master, input_fd, app_path, output, ordered, payload, label, drop_hex=None):
    before = len(callback_events(app_path))
    escaped = "".join(chr(byte) if 0x20 <= byte < 0x7f and byte not in (0x5c, 0x27)
                       else f"\\x{byte:02x}" for byte in payload)
    surface.control(root, "send-text", escaped)
    chunks = read_window(input_fd, WINDOW_NS / 1e9)
    raw = b"".join(data for _, data in chunks)
    passed, dropped = raw, b""
    if drop_hex:
        target = bytes.fromhex(drop_hex)
        if target in raw:
            passed = raw.replace(target, b"", 1)
            dropped = target
    if passed:
        write_fd(master, passed)
    pump(master, .08, output, ordered)
    after = callback_events(app_path)
    return {"event": label, "source": "kitty-send-text-injected", "sent_hex": payload.hex(),
            "raw_hex": raw.hex(), "forwarded_hex": passed.hex(), "dropped_hex": dropped.hex(),
            "callbacks_before": before, "callbacks_after": len(after), "callbacks": after[before:]}


def send_key_raw(root, master, input_fd, app_path, output, ordered, key, label):
    before = len(callback_events(app_path))
    begin = stamp()
    result = "returned"
    try:
        surface.control(root, "send-key", *key.split(" "))
    except subprocess.CalledProcessError as error:
        result = "failed:" + type(error).__name__
    chunks = read_window(input_fd, WINDOW_NS / 1e9)
    raw = b"".join(data for _, data in chunks)
    if raw:
        write_fd(master, raw)
    pump(master, .08, output, ordered)
    after = callback_events(app_path)
    return {"event": label, "key_spec": key, "source": "kitty-send-key-synthetic", "command_result": result,
            "start_ns": begin, "finished_ns": stamp(), "reads": [[ns, data.hex()] for ns, data in chunks],
            "raw_hex": raw.hex(), "forwarded_hex": raw.hex(), "callbacks_before": before,
            "callbacks_after": len(after), "callbacks": after[before:]}


def wait_file(path, master, output, ordered, timeout):
    deadline = time.monotonic() + timeout
    while not path.exists() and time.monotonic() < deadline:
        pump(master, .02, output, ordered)
    return path.exists()


def main_child():
    root = Path(sys.argv[2])
    route = sys.argv[3]
    app_dir = Path(sys.argv[4])
    result = {}
    try:
        child(root, route, app_dir)
    except BaseException as error:
        result["failure"] = type(error).__name__
        result["control"] = str(error)[:120]
    finally:
        # child() writes its own bounded result on completion through this file.
        pass


def main():
    if sys.argv[1] == "--next":
        print(os.read(0, 256).hex(), flush=True)
        return
    if sys.argv[1] == "--child":
        child(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
        return
    if len(sys.argv) != 3:
        raise SystemExit("usage: key-events.py /Applications/kitty.app /path/to/ink-fixture")
    kitty_app, ink_source = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    exe = kitty_app / "Contents/MacOS/kitty"
    result = {"question": "Q17.1", "method": "M17.2", "utc": datetime.now(timezone.utc).isoformat(),
              "node": subprocess.check_output(["node", "--version"], text=True).strip(),
              "npm": subprocess.check_output(["npm", "--version"], text=True).strip(),
              "collector_sha256": surface.digest(__file__), "app_source_sha256": surface.digest(
                  Path(__file__).with_name("key-events-app.mjs")), "harness_sha256": surface.digest(surface.__file__),
              "kitty": subprocess.check_output([exe, "--version"], text=True).strip(),
              "kitty_sha256": surface.digest(exe), "tmux": subprocess.check_output(["tmux", "-V"], text=True).strip(),
              "grid": [80, 24], "profile": surface.PROFILE, "runs": {}}
    try:
        with tempfile.TemporaryDirectory(prefix="c3-key-events-", dir="/tmp") as app_tmp:
            app_dir = Path(app_tmp)
            for name in ("package.json", "package-lock.json"):
                shutil.copy2(ink_source / name, app_dir / name)
            shutil.copy2(Path(__file__).with_name("key-events-app.mjs"), app_dir / "key-events-app.mjs")
            subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                           cwd=app_dir, check=True, capture_output=True, timeout=60)
            result["ink_lock_sha256"] = surface.digest(app_dir / "package-lock.json")
            for route in ("direct", "tmux"):
                row = result["runs"][route] = {}
                with tempfile.TemporaryDirectory(prefix="e61-", dir="/tmp") as private:
                    surface.launch(Path(private), exe, Path(__file__).resolve(), route, row,
                                   [str(app_dir)], 55)
                row["removed"] = not Path(private).exists()
    except BaseException as error:
        result["failure"] = type(error).__name__
    finally:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
