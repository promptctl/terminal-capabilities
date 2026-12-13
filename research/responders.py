#!/usr/bin/env python3
"""Collect and compare M05.1 responder transcripts using private PTYs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import platform
import select
import shlex
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty
import uuid
from datetime import datetime, timezone


WINDOW_MS = 150
LIMIT = 4096
HINTS = {
    "TERM": "xterm-256color",
    "COLORTERM": "truecolor",
    "TERM_PROGRAM": "iTerm.app",
    "TERM_PROGRAM_VERSION": "3.5.0",
}
PROBES = [
    ("xtversion", bytes.fromhex("1b 5b 3e 30 71")),
    ("da1", bytes.fromhex("1b 5b 63")),
    ("decrqm_2004", bytes.fromhex("1b 5b 3f 32 30 30 34 24 70")),
    ("decrqm_2026", bytes.fromhex("1b 5b 3f 32 30 32 36 24 70")),
    ("decrqm_2027", bytes.fromhex("1b 5b 3f 32 30 32 37 24 70")),
    ("keyboard_flags", bytes.fromhex("1b 5b 3f 75")),
    ("background", bytes.fromhex("1b 5d 31 31 3b 3f 07")),
    ("xtgettcap_tn", bytes.fromhex("1b 50 2b 71 35 34 34 65 1b 5c")),
    ("cursor_position", bytes.fromhex("1b 5b 36 6e")),
]


def _pane_observe(result_path: pathlib.Path) -> None:
    """Run in the private child PTY and publish only a complete transcript."""
    fd = sys.stdin.fileno()
    if not os.isatty(fd) or not os.isatty(sys.stdout.fileno()):
        raise RuntimeError("child stdin and stdout must both be PTYs")
    before = termios.tcgetattr(fd)
    records = []
    try:
        tty.setraw(fd)
        for name, request in PROBES:
            started = time.monotonic_ns()
            written = os.write(sys.stdout.fileno(), request)
            if written != len(request):
                raise RuntimeError(f"incomplete {name} request write: {written}/{len(request)}")
            data = bytearray()
            deadline = time.monotonic() + WINDOW_MS / 1000
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                ready, _, _ = select.select([fd], [], [], remaining)
                if not ready:
                    break
                chunk = os.read(fd, LIMIT + 1 - len(data))
                if not chunk:
                    raise RuntimeError(f"PTY closed during {name}")
                data.extend(chunk)
                if len(data) > LIMIT:
                    raise RuntimeError(f"{name} input exceeded {LIMIT}-byte limit")
            elapsed_ns = time.monotonic_ns() - started
            if elapsed_ns < WINDOW_MS * 1_000_000:
                raise RuntimeError(f"{name} observation window was short")
            if truncated_frame(bytes(data)):
                raise RuntimeError(f"truncated response frame during {name}: {bytes(data).hex(' ')}")
            records.append({
                "name": name,
                "request_hex": request.hex(" "),
                "reply_hex": bytes(data).hex(" "),
                "received_bytes": len(data),
                "elapsed_ns": elapsed_ns,
                "window_ms": WINDOW_MS,
                "outcome": classify(name, bytes(data)),
            })
    finally:
        # [LAW:effects-at-boundaries] Restore only this disposable child PTY.
        termios.tcsetattr(fd, termios.TCSAFLUSH, before)
    restored = termios.tcgetattr(fd) == before
    if not restored:
        raise RuntimeError("child PTY modes did not restore exactly")
    result = {
        "term": os.environ.get("TERM"),
        "term_program": os.environ.get("TERM_PROGRAM"),
        "term_program_version": os.environ.get("TERM_PROGRAM_VERSION"),
        "colorterm": os.environ.get("COLORTERM"),
        "tmux_present": bool(os.environ.get("TMUX")),
        "screen_present": bool(os.environ.get("STY")),
        "tty_pair": os.ttyname(fd) == os.ttyname(sys.stdout.fileno()),
        "restored": restored,
        "probes": records,
    }
    temp = result_path.with_suffix(".pending")
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(result, stream)
    os.replace(temp, result_path)


def classify(name: str, data: bytes) -> str:
    """Keep recognized status 0, status 2 and silence distinct."""
    if not data:
        return "silence"
    if name.startswith("decrqm_"):
        expected_mode = name.removeprefix("decrqm_").encode()
        prefix = b"\x1b[?"
        if data.startswith(prefix) and data.endswith(b"$y"):
            fields = data[len(prefix):-2].split(b";")
            if len(fields) == 2 and fields[0] == expected_mode and fields[1] in (b"0", b"2"):
                return f"status_{fields[1].decode()}"
        return "other_reply"
    return "reply"


def truncated_frame(data: bytes) -> bool:
    """Recognize incomplete CSI, DCS and OSC frames in a bounded capture."""
    if data.startswith(b"\x1b["):
        return not any(0x40 <= byte <= 0x7E for byte in data[2:])
    if data.startswith(b"\x1bP"):
        return not data.endswith(b"\x1b\\")
    if data.startswith(b"\x1b]"):
        return not (data.endswith(b"\x07") or data.endswith(b"\x1b\\"))
    return False


def _run(argv: list[str], env: dict[str, str], timeout: float = 8) -> subprocess.CompletedProcess:
    result = subprocess.run(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=timeout, check=False)
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"{argv[0]} exited {result.returncode}: {detail or '(no stderr)'}")
    return result


def _wait_result(path: pathlib.Path, deadline: float) -> dict:
    while time.monotonic() < deadline:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        time.sleep(0.02)
    raise TimeoutError("child did not publish a complete observation")


def _collect_case(label: str, root: pathlib.Path, base_env: dict[str, str],
                  tmux_bin: str, screen_bin: str, python: str) -> dict:
    case_dir = pathlib.Path(tempfile.mkdtemp(prefix=f"{label}-", dir=root))
    result_path = case_dir / "observation.json"
    child = [python, "-I", str(pathlib.Path(__file__).resolve()), "--child", str(result_path)]
    env = {**base_env, **HINTS, "HOME": str(case_dir), "TMPDIR": str(case_dir),
           "SCREENDIR": str(case_dir)}
    env.pop("TMUX", None)
    env.pop("STY", None)
    tmux_socket = str(case_dir / "tmux.sock")
    tmux_base = [tmux_bin, "-S", tmux_socket, "-f", "/dev/null"]
    screen_name = f"p{uuid.uuid4().hex[:10]}"
    top_server = None
    complete = False
    case_record = None
    try:
        if label == "tmux":
            command = f"echo started > {shlex.quote(str(case_dir / 'started'))}; exec {shlex.join(child)}"
            _run(tmux_base + ["new-session", "-d", "-s", "probe", command], env)
            top_server = "tmux"
        elif label == "screen":
            _run([screen_bin, "-dmS", screen_name, "-c", "/dev/null", *child], env)
            top_server = "screen"
        elif label == "screen-inside-tmux":
            # [LAW:effects-at-boundaries] The attached Screen client runs in this private tmux pane.
            command = [screen_bin, "-mS", screen_name, "-c", "/dev/null", *child]
            command_line = f"exec {shlex.join(command)}"
            _run(tmux_base + ["new-session", "-d", "-s", "probe", command_line], env)
            top_server = "tmux"
        elif label == "tmux-inside-screen":
            # Screen supplies the PTY for an attached private tmux client.
            command = tmux_base + ["new-session", "-s", "probe", shlex.join(child)]
            _run([screen_bin, "-dmS", screen_name, "-c", "/dev/null", *command], env)
            top_server = "screen"
        else:
            raise ValueError(f"unknown case: {label}")

        try:
            result = _wait_result(result_path, time.monotonic() + 12)
        except TimeoutError as error:
            pane = subprocess.run(tmux_base + ["capture-pane", "-p", "-t", "probe"], env=env,
                                  capture_output=True, text=True).stdout if top_server == "tmux" else ""
            raise RuntimeError(f"{error}; pane output: {pane!r}") from error
        if "error" in result:
            raise RuntimeError(f"child capture failed: {result['error']}")
        if len(result["probes"]) != len(PROBES) or not result["restored"] or not result["tty_pair"]:
            raise RuntimeError(f"invalid child transcript for {label}")
        expected_tmux = label in ("tmux", "screen-inside-tmux", "tmux-inside-screen")
        expected_screen = label in ("screen", "screen-inside-tmux", "tmux-inside-screen")
        if result["tmux_present"] != expected_tmux or result["screen_present"] != expected_screen:
            raise RuntimeError(f"topology markers do not match {label}: {result!r}")
        if label == "screen-inside-tmux" and result["term"] != "screen":
            raise RuntimeError(f"Screen-inside-tmux child TERM unexpected: {result['term']!r}")
        elif label == "tmux-inside-screen" and result["term"] not in ("tmux", "tmux-256color"):
            raise RuntimeError(f"tmux-inside-Screen child TERM unexpected: {result['term']!r}")
        elif label == "screen" and result["term"] != "screen":
            raise RuntimeError(f"Screen child TERM unexpected: {result['term']!r}")
        elif label == "tmux" and result["term"] not in ("tmux", "tmux-256color"):
            raise RuntimeError(f"tmux child TERM unexpected: {result['term']!r}")
        pty_paths = {
            "tmux": ["tmux"], "screen": ["screen"],
            "screen-inside-tmux": ["tmux", "screen"],
            "tmux-inside-screen": ["screen", "tmux"],
        }
        case_record = {"case": label, "top_server": top_server,
                       "setup": {"outer_session_detached": True, "gui_client_attached": False,
                                 "configuration": "tmux -f /dev/null; Screen -c /dev/null",
                                 "pty_paths": pty_paths[label]},
                       "child": result}
        complete = True
    finally:
        # Remove any inner named server before tearing down the outer layer.
        subprocess.run([screen_bin, "-S", screen_name, "-X", "quit"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(tmux_base + ["kill-session", "-t", "probe"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if complete:
            tmux_alive = subprocess.run(tmux_base + ["has-session", "-t", "probe"], env=env,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            listing = subprocess.run([screen_bin, "-ls"], env=env, capture_output=True, text=True)
            screen_alive = screen_name in listing.stdout or screen_name in listing.stderr
            if tmux_alive or screen_alive:
                raise RuntimeError(f"private session cleanup failed for {label}")
            case_record["setup"]["cleanup_verified"] = True
        if complete:
            shutil.rmtree(case_dir, ignore_errors=True)
    return case_record


def capture() -> dict:
    tmux_bin = shutil.which("tmux")
    screen_bin = shutil.which("screen")
    if not tmux_bin or not screen_bin:
        raise RuntimeError("M05.1 requires both tmux and GNU Screen")
    # [LAW:effects-at-boundaries] Keep PTYs, sockets and temporary data in this repository.
    scratch_root = pathlib.Path(__file__).resolve().parents[1] / ".rs"
    scratch_root.mkdir(mode=0o700, exist_ok=True)
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=scratch_root))
    os.chmod(scratch, 0o700)
    base_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "LANG": "C.UTF-8", "LC_ALL": "C", "HOME": str(scratch)}
    # Each path gets a fresh server and independent case directory.
    cases = [_collect_case(label, scratch, base_env, tmux_bin, screen_bin, sys.executable)
             for label in ("tmux", "screen", "screen-inside-tmux", "tmux-inside-screen")]
    record = {
        "question": "Q05.1",
        "method": "M05.1",
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "instrument": "research/responders.py",
        "instrument_sha256": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
        "host": {"system": platform.system(), "release": platform.release(),
                 "machine": platform.machine(), "python": platform.python_version()},
        "tools": {"tmux_path": tmux_bin,
                  "tmux_version": subprocess.run([tmux_bin, "-V"], capture_output=True,
                                                   text=True, check=True).stdout.strip(),
                  "screen_path": screen_bin,
                  "screen_version": _version(screen_bin, "-v")},
        "terminfo_entries": _terminfo_entries(scratch, base_env),
        "hints": HINTS,
        "input_policy": "Only the nine recorded synthetic requests were written; no keyboard input was supplied.",
        "session_policy": "Fresh private detached outer session per case; no normal user session was targeted.",
        "window_ms": WINDOW_MS,
        "cases": cases,
    }
    shutil.rmtree(scratch, ignore_errors=True)
    return record


def _version(executable: str, flag: str) -> str:
    result = subprocess.run([executable, flag], capture_output=True, text=True, check=False)
    return (result.stdout.strip() or result.stderr.strip()).splitlines()[0]


def _terminfo_entries(home: pathlib.Path, env: dict[str, str]) -> dict:
    infocmp = shutil.which("infocmp", path=env["PATH"])
    if not infocmp:
        return {"available": False}
    lookup_env = {**env, "HOME": str(home)}
    entries = {}
    for name in ("xterm-256color", "tmux-256color", "screen"):
        result = subprocess.run([infocmp, "-x", name], env=lookup_env,
                                capture_output=True, text=True, check=False)
        entries[name] = {
            "exit_code": result.returncode,
            "source": result.stderr.strip() or None,
            "entry": result.stdout if result.returncode == 0 else None,
        }
    return {"available": True, "path": infocmp, "entries": entries}


def print_comparison(record: dict) -> None:
    cases = record["cases"]
    by_name = {case["case"]: case for case in cases}
    expected = {"tmux", "screen", "screen-inside-tmux", "tmux-inside-screen"}
    if set(by_name) != expected:
        raise ValueError(f"comparison requires exactly four M05.1 cases, got {sorted(by_name)}")
    paths = {"tmux": ["tmux"], "screen": ["screen"],
             "screen-inside-tmux": ["tmux", "screen"],
             "tmux-inside-screen": ["screen", "tmux"]}
    for name, case in by_name.items():
        setup = case["setup"]
        if (not setup["outer_session_detached"] or setup["gui_client_attached"]
                or not setup["cleanup_verified"]
                or setup["pty_paths"] != paths[name]):
            raise ValueError(f"control check failed: invalid detached path for {name}")
    screen_control = by_name["screen"]["child"]
    tmux_control = by_name["tmux"]["child"]
    nested_screen = by_name["screen-inside-tmux"]["child"]
    nested_tmux = by_name["tmux-inside-screen"]["child"]
    controls = [screen_control, tmux_control, nested_screen, nested_tmux]
    if any(not item["restored"] or not item["tty_pair"] or len(item["probes"]) != len(PROBES)
           for item in controls):
        raise ValueError("control check failed: incomplete transcript or PTY restoration")
    if not (screen_control["screen_present"] and not screen_control["tmux_present"]
            and tmux_control["tmux_present"] and not tmux_control["screen_present"]
            and nested_screen["screen_present"] and nested_screen["tmux_present"]
            and nested_tmux["screen_present"] and nested_tmux["tmux_present"]):
        raise ValueError("control check failed: standalone or nested topology markers disagree")
    expected_requests = [request.hex(" ") for _, request in PROBES]
    for path in controls:
        if [probe["request_hex"] for probe in path["probes"]] != expected_requests:
            raise ValueError("control check failed: request transcript differs from M05.1")
        for (name, _), probe in zip(PROBES, path["probes"]):
            raw = bytes.fromhex(probe["reply_hex"])
            if truncated_frame(raw):
                raise ValueError(f"control check failed: {name} reply frame is truncated")
            if probe["outcome"] != classify(name, raw):
                raise ValueError(f"control check failed: {name} classification disagrees with raw reply")
    screen_matches = sum(a["reply_hex"] == b["reply_hex"] for a, b in
                         zip(screen_control["probes"], nested_screen["probes"]))
    tmux_matches = sum(a["reply_hex"] == b["reply_hex"] for a, b in
                       zip(tmux_control["probes"], nested_tmux["probes"]))
    print(f"Controls: PASS standalone/nested PTY markers; modes restored. Inner transcript matches standalone: Screen {screen_matches}/9, tmux {tmux_matches}/9.")
    names = [case["case"] for case in cases]
    print("probe\t" + "\t".join(names))
    for index, (name, _) in enumerate(PROBES):
        cells = []
        for case in cases:
            probe = case["child"]["probes"][index]
            cells.append(f"{probe['outcome']} [{probe['reply_hex'] or '—'}]")
        print(name + "\t" + "\t".join(cells))
    print("\nInterpretation: silence is an observation window with no bytes; status_0 and status_2 are distinct replies.")
    print("DA1 equality does not identify a responder. These PTYs do not establish what a GUI displayed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", type=pathlib.Path, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=pathlib.Path, help="write captured JSON evidence to this path")
    parser.add_argument("--compare", type=pathlib.Path, help="compare an existing evidence JSON offline")
    args = parser.parse_args()
    if args.child:
        try:
            _pane_observe(args.child)
        except Exception as error:
            temp = args.child.with_suffix(".pending")
            with temp.open("x", encoding="utf-8") as stream:
                json.dump({"error": f"{type(error).__name__}: {error}"}, stream)
            os.replace(temp, args.child)
        return
    if args.compare:
        print_comparison(json.loads(args.compare.read_text(encoding="utf-8")))
        return
    record = capture()
    rendered = json.dumps(record, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)


if __name__ == "__main__":
    main()
