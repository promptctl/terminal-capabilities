"""Offline M07.2 replay. Validates recorded delivery, not just registration."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COLLECTOR = Path(__file__).with_name("collect.py")
EXPECTED = {
    ("tmux 3.2a", "unsupported"): (False, True),
    ("tmux 3.3", "off"): (True, False),
    ("tmux 3.3", "on"): (True, True),
    ("tmux 3.8a", "off"): (True, False),
    ("tmux 3.8a", "on"): (True, True),
}


def validate(data, collector_bytes):
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    controls = data.get("controls", {})
    require(data.get("question") == "Q07.1", "wrong question")
    require(data.get("method") == "M07.2", "wrong method")
    require(hashlib.sha256(collector_bytes).hexdigest() == data.get("recorder_sha256"), "collector digest mismatch")
    require(controls.get("synthetic_only") is True, "synthetic-only control missing")
    require(controls.get("actual_client_pty") is True, "actual client PTY control missing")
    require(controls.get("outer_term") == "xterm-256color", "unexpected terminal description")
    frame_hex = controls.get("frame_hex", "")
    try:
        frame = bytes.fromhex(frame_hex)
    except ValueError:
        frame = b""
    require(bool(frame) and hashlib.sha256(frame).hexdigest() == controls.get("frame_sha256"), "input frame digest mismatch")
    require(frame.startswith(b"\x1bPtmux;") and b"SAFE_CONTROL" in frame, "passthrough stimulus or neighboring control malformed")
    cases = data.get("cases")
    require(isinstance(cases, list) and len(cases) == len(EXPECTED), "case set incomplete")
    seen = set()
    # [LAW:behavior-not-structure] The expected result is checked against raw bytes emitted to the client PTY.
    for case in cases if isinstance(cases, list) else []:
        key = (case.get("version"), case.get("setting"))
        require(key in EXPECTED and key not in seen, "unknown or duplicate case")
        seen.add(key)
        if key not in EXPECTED:
            continue
        supported, delivered = EXPECTED[key]
        require(case.get("option_supported") is supported, f"{key}: option support disagrees")
        if key[1] == "unsupported":
            require(case.get("unsupported_set_error") == "invalid option: allow-passthrough", f"{key}: unsupported option probe absent")
        require(case.get("link_uri_delivered") is delivered, f"{key}: delivered URI outcome disagrees")
        require(case.get("control_text_delivered") is True, f"{key}: neighboring text control failed")
        require(case.get("client_exit") == 0, f"{key}: client did not exit cleanly")
        require(case.get("fixture_termios_restored") is True, f"{key}: PTY fixture not restored")
        require(case.get("server_cleaned") is True, f"{key}: private server remains")
        require(case.get("description") == "xterm-256color", f"{key}: description differs")
        require(case.get("client_report") == "xterm-256color|80|24", f"{key}: actual client description or geometry differs")
        require(case.get("input_frame_hex") == frame_hex, f"{key}: stimulus differs")
        require(case.get("pane_input_bytes") == len(frame), f"{key}: intact pane input not verified")
        require(case.get("capture_window_ms") == 500, f"{key}: observation window differs")
        require(case.get("elapsed_ns", 0) > 0, f"{key}: timing absent")
        require(case.get("pendin_after_client") is True, f"{key}: observed PTY cleanup difference absent")
        require(case.get("termios_changed_fields") == [3], f"{key}: unexpected termios delta")
        try:
            output = bytes.fromhex(case.get("output_hex", ""))
        except ValueError:
            output = b""
        uri = b"\x1b]8;;https://synthetic.invalid/id\x1b\\"
        require((uri in output) is delivered, f"{key}: raw delivered bytes contradict outcome")
        require(b"SAFE_CONTROL" in output, f"{key}: raw neighboring control absent")
        facts = case.get("terminfo_extensions", {})
        require(facts.get("Ms") is True and facts.get("Hls") is False, f"{key}: installed terminfo facts missing")
        require(bool(case.get("binary_sha256")) and len(case["binary_sha256"]) == 64, f"{key}: binary identity missing")
        require(bool(case.get("terminfo_sha256")) and len(case["terminfo_sha256"]) == 64, f"{key}: description identity missing")
    require(seen == set(EXPECTED), "expected cases not all present")
    require(data.get("failures") == [], "valid capture includes an invalid case")
    prov = data.get("provenance", {})
    require(prov.get("tmux_3.2a_url", "").startswith("https://github.com/tmux/tmux/releases/"), "3.2a official source missing")
    require(prov.get("tmux_3.3_url", "").startswith("https://github.com/tmux/tmux/releases/"), "3.3 official source missing")
    return errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT / "research/foundations/builds/E28.json"
    data = json.loads(path.read_text())
    errors = validate(data, COLLECTOR.read_bytes())
    if errors:
        raise SystemExit("INVALID\n" + "\n".join(f"- {e}" for e in errors))
    for case in data["cases"]:
        state = "delivered" if case["link_uri_delivered"] else "not delivered"
        print(f"{case['version']} allow-passthrough={case['setting']}: option_supported={case['option_supported']} · OSC 8 {state} · SAFE_CONTROL delivered · PENDIN after client={case['pendin_after_client']} · fixture restored={case['fixture_termios_restored']}")
    print("Valid E28 comparison; URI delivery was checked against raw attached-client PTY bytes.")


if __name__ == "__main__":
    main()
