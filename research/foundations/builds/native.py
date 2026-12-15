"""M07.4 native OSC 8 forwarding through isolated tmux clients."""
import hashlib, json, os, pty, select, socket, subprocess, sys, tempfile, termios, time, platform
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / ".lit/builds"
FRAME = b"\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\ SAFE_CONTROL\r\n"
BUILDS = [("3.3a", SCRATCH / "prefixes/tmux-3.3a/bin/tmux"),
          ("3.4", SCRATCH / "prefixes/tmux-3.4/bin/tmux")]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def readfd(fd, seconds):
    end, out = time.monotonic() + seconds, bytearray()
    while time.monotonic() < end:
        ready, _, _ = select.select([fd], [], [], max(0, end - time.monotonic()))
        if not ready:
            break
        try:
            data = os.read(fd, 32768)
        except OSError:
            break
        if not data:
            break
        out.extend(data)
        if len(out) > 2_000_000:
            raise RuntimeError("client output cap exceeded")
    return bytes(out)


def pane(path):
    with socket.socket(socket.AF_UNIX) as conn:
        conn.connect(path)
        for line in conn.makefile("rb"):
            if line.strip() == b"frame":
                n = os.write(1, FRAME)
                conn.sendall(f"sent:{n}\n".encode())
            elif line.strip() == b"stop":
                return


def run(label, binary, feature_enabled):
    binary = Path(binary).resolve()
    version = subprocess.check_output([str(binary), "-V"], text=True, timeout=3).strip()
    started = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="native-", dir=SCRATCH / "runs") as td:
        temp = Path(td)
        env = {"PATH": os.environ["PATH"], "HOME": str(temp), "TERM": "xterm-256color",
               "LC_ALL": "C", "TERMINFO": "/usr/share/terminfo"}
        conf = "set -g status off\nset -g set-titles off\nset -g default-terminal xterm-256color\n"
        (temp / "conf").write_text(conf)
        base = [str(binary), "-S", str(temp / "sock"), "-f", str(temp / "conf")]

        def tmux(*args, check=True):
            return subprocess.run([*base, *args], env=env, text=True, capture_output=True,
                                  timeout=5, check=check)

        listener = socket.socket(socket.AF_UNIX)
        listener.bind(str(temp / "pane")); listener.listen(1); listener.settimeout(8)
        tmux("new-session", "-d", "-x", "80", "-y", "24", "-s", "lab",
             sys.executable, "-I", str(Path(__file__).resolve()), "--pane", str(temp / "pane"))
        server = int(tmux("display-message", "-p", "#{pid}").stdout.strip())
        master, slave = pty.openpty(); termios.tcsetwinsize(slave, (24, 80)); original = termios.tcgetattr(slave)
        command = [*base]
        if feature_enabled:
            command += ["-T", "hyperlinks"]
        command += ["attach-session", "-t", "lab"]
        client = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave,
                                  env=env, start_new_session=True)
        conn, _ = listener.accept(); conn.settimeout(5); reader = conn.makefile("rb")
        deadline, report = time.monotonic() + 5, ""
        while time.monotonic() < deadline:
            report = tmux("list-clients", "-F", "#{client_termname}|#{client_width}|#{client_height}|#{client_termfeatures}").stdout.strip()
            if report:
                break
            time.sleep(.02)
        if not report:
            raise TimeoutError("attached client absent")
        readfd(master, .2)
        stimulus = time.monotonic_ns()
        conn.sendall(b"frame\n")
        expected = f"sent:{len(FRAME)}".encode()
        if reader.readline().strip() != expected:
            raise RuntimeError("pane did not accept the complete stimulus")
        output = readfd(master, .5)
        elapsed_response = time.monotonic_ns() - stimulus
        os.write(master, b"\x02d")
        try:
            exit_code = client.wait(timeout=4)
        except subprocess.TimeoutExpired:
            client.kill(); client.wait()
            raise TimeoutError("client did not detach")
        after = termios.tcgetattr(slave)
        changed = [i for i, (before, current) in enumerate(zip(original, after)) if before != current]
        pendin = bool(after[3] & 0x20000000)
        termios.tcflush(slave, termios.TCIOFLUSH)
        termios.tcsetattr(slave, termios.TCSANOW, original)
        restored = termios.tcgetattr(slave) == original
        tmux("kill-session", "-t", "lab", check=False)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                os.kill(server, 0)
            except ProcessLookupError:
                break
            time.sleep(.01)
        try:
            os.kill(server, 0); server_cleaned = False
        except ProcessLookupError:
            server_cleaned = True
        conn.close(); reader.close(); listener.close(); os.close(master); os.close(slave)
        features = report.split("|", 3)[3].split(",") if report.count("|") == 3 else []
        applied = "hyperlinks" in features
        eligible = not feature_enabled or applied
        return {"label": label, "version": version, "binary_sha256": sha(binary),
                "feature_requested": "hyperlinks" if feature_enabled else "default",
                "feature_applied": applied, "delivery_eligible": eligible,
                "feature_control_failure": None if eligible else "requested hyperlinks absent from attached-client feature report",
                "observed_client_features": features, "client_report": report,
                "term": "xterm-256color", "geometry": [80, 24],
                "configuration": {"status": "off", "titles": "off", "default_terminal": "xterm-256color",
                                  "allow_passthrough": "unset"},
                "config_sha256": hashlib.sha256(conf.encode()).hexdigest(),
                "input_frame_hex": FRAME.hex(), "pane_input_bytes": len(FRAME),
                "output_hex": output.hex(), "osc8_delivered": b"\x1b]8;id=" in output and b"https://synthetic.invalid/id\x1b\\" in output,
                "control_delivered": b"SAFE_CONTROL" in output,
                "capture_window_ms": 500, "response_elapsed_ns": elapsed_response,
                "client_exit": exit_code, "termios_changed_fields": changed,
                "pendin_after_client": pendin, "fixture_restored": restored,
                "server_cleaned": server_cleaned, "elapsed_ns": time.monotonic_ns() - started}


def collect():
    (SCRATCH / "runs").mkdir(parents=True, exist_ok=True)
    cases, failures = [], []
    for label, binary in BUILDS:
        for enabled in (False, True):
            try:
                cases.append(run(label, binary, enabled))
            except Exception as exc:
                failures.append({"build": label, "feature": "hyperlinks" if enabled else "default",
                                 "error": type(exc).__name__, "detail": str(exc)[:240]})
    info = subprocess.check_output(["infocmp", "-x", "xterm-256color"], text=True,
                                   env={**os.environ, "TERMINFO": "/usr/share/terminfo"})
    return {"question": "Q07.1", "method": "M07.4", "protocol_revision": "M07.4-r1",
            "utc": datetime.now(timezone.utc).isoformat(),
            "recorder_sha256": sha(__file__),
            "provenance": {"tmux_3.3a_url": "https://github.com/tmux/tmux/releases/download/3.3a/tmux-3.3a.tar.gz",
                           "tmux_3.3a_tar_sha256": sha(SCRATCH / "src/tmux-3.3a.tar.gz"),
                           "tmux_3.3a_configure": "--prefix isolated --disable-utf8proc",
                           "tmux_3.4_url": "https://github.com/tmux/tmux/releases/download/3.4/tmux-3.4.tar.gz",
                           "tmux_3.4_tar_sha256": sha(SCRATCH / "src/tmux-3.4.tar.gz"),
                           "tmux_3.4_configure": "--prefix isolated --disable-utf8proc",
                           "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
                           "libevent": subprocess.check_output(["pkg-config", "--modversion", "libevent_core"], text=True).strip(),
                           "utf8proc": "disabled for both official release builds",
                           "platform": {"system": platform.system(), "release": platform.release(), "arch": platform.machine()},
                           "python": platform.python_version()},
            "controls": {"synthetic_only": True, "description": "xterm-256color",
                         "terminfo_sha256": hashlib.sha256(info.encode()).hexdigest(),
                         "frame_hex": FRAME.hex(), "neighbor_control": "SAFE_CONTROL",
                         "actual_attached_client_pty": True, "passthrough": False},
            "cases": cases, "failures": failures}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--pane":
        pane(sys.argv[2])
    else:
        json.dump(collect(), sys.stdout, indent=2); print()
