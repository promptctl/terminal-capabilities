"""Offline M07.2–3 replay of attached-client bytes and link cells."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COLLECTOR = Path(__file__).with_name("collect.py")
CONDITIONS = {
    ("tmux 3.2a", "unsupported"), ("tmux 3.3", "off"), ("tmux 3.3", "on"),
    ("tmux 3.8a", "off"), ("tmux 3.8a", "on"),
}
LINK = b"\x1b]8;;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\"


def link_cells(record):
    """Return observed target spans. The version label never decides which cells link."""
    if record["question"] != "Q07.1" or record["method"] != "M07.3":
        raise ValueError("unregistered grid comparison")
    recorder = Path(__file__).with_name("alacritty.py")
    if hashlib.sha256(recorder.read_bytes()).hexdigest() != record["recorder_sha256"]:
        raise ValueError("Alacritty recorder changed")
    frame = b"[\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\there\x1b]8;;\x1b\\] [there]"
    if record["source_hex"] != frame.hex() or len(record["runs"]) != 2:
        raise ValueError("incomplete Alacritty pair")
    old, new = record["runs"]
    if old["child"] != new["child"] or old["binary_sha256"] == new["binary_sha256"]:
        raise ValueError("different child conditions or identical executables")
    outcomes = {}
    for case, revision in zip(record["runs"], ("0.10.1 (2844606)", "0.11.0 (8dbaa0b)"), strict=True):
        if (case["version"] != "alacritty " + revision or case["exit"] != 0 or
                case["elapsed_ns"] <= 0 or case["child"]["tty"] is not True or
                case["child"]["term"] != "xterm-256color" or case["child"]["sent"] != len(frame)
                or case["recording_hex"] != frame.hex() or (case["columns"], case["lines"]) != (40, 8)):
            raise ValueError(f"build, grid or PTY control failed on {revision}")
        row, = case["rows"]
        if "".join(cell["c"] for cell in row) != "[there] [there]":
            raise ValueError(f"sample cells missing on {revision}")
        targets = {}
        for column, cell in enumerate(row, 1):
            extra = cell["extra"]
            if extra is not None and extra.get("hyperlink") is not None:
                link = extra["hyperlink"]["inner"]
                targets[column] = (link["id"], link["uri"])
        outcomes[revision] = targets
    return outcomes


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
    require(isinstance(cases, list) and len(cases) == len(CONDITIONS), "case set incomplete")
    seen = set()
    # [LAW:behavior-not-structure] The expected result is checked against raw bytes emitted to the client PTY.
    for case in cases if isinstance(cases, list) else []:
        key = (case.get("version"), case.get("setting"))
        require(key in CONDITIONS and key not in seen, "unknown or duplicate case")
        seen.add(key)
        if key not in CONDITIONS:
            continue
        require(case.get("option_supported") is (key[1] != "unsupported"), f"{key}: option support disagrees")
        if key[1] == "unsupported":
            require(case.get("unsupported_set_error") == "invalid option: allow-passthrough", f"{key}: unsupported option probe absent")
        else:
            require(case.get("option_value") == key[1], f"{key}: option readback disagrees")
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
        require(type(case.get("pendin_after_client")) is bool and
                isinstance(case.get("termios_changed_fields"), list), f"{key}: missing termios observations")
        try:
            output = bytes.fromhex(case.get("output_hex", ""))
        except ValueError:
            output = b""
        require((LINK in output) is case.get("link_uri_delivered"), f"{key}: raw delivered bytes contradict outcome")
        require(b"SAFE_CONTROL" in output, f"{key}: raw neighboring control absent")
        facts = case.get("terminfo_extensions", {})
        require(facts.get("Ms") is True and facts.get("Hls") is False, f"{key}: installed terminfo facts missing")
        require(bool(case.get("binary_sha256")) and len(case["binary_sha256"]) == 64, f"{key}: binary identity missing")
        require(bool(case.get("terminfo_sha256")) and len(case["terminfo_sha256"]) == 64, f"{key}: description identity missing")
    require(seen == CONDITIONS, "expected cases not all present")
    for version in {v for v, _ in CONDITIONS}:
        identities = {(row["binary_sha256"], row["terminfo_sha256"]) for row in cases
                      if row["version"] == version}
        require(len(identities) == 1, f"{version}: build or description varies across settings")
    require(data.get("failures") == [], "valid capture includes an invalid case")
    prov = data.get("provenance", {})
    require(prov.get("tmux_3.2a_url", "").startswith("https://github.com/tmux/tmux/releases/"), "3.2a official source missing")
    require(prov.get("tmux_3.3_url", "").startswith("https://github.com/tmux/tmux/releases/"), "3.3 official source missing")
    return errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT / "research/foundations/builds/E28.json"
    data = json.loads(path.read_text())
    if data["method"] == "M07.3":
        for version, cells in link_cells(data).items():
            print(f"Alacritty {version} · linked columns {cells}")
        return
    errors = validate(data, COLLECTOR.read_bytes())
    if errors:
        raise SystemExit("INVALID\n" + "\n".join(f"- {e}" for e in errors))
    for case in data["cases"]:
        state = "delivered" if case["link_uri_delivered"] else "not delivered"
        print(f"{case['version']} allow-passthrough={case['setting']}: option_supported={case['option_supported']} · OSC 8 {state} · SAFE_CONTROL delivered · PENDIN after client={case['pendin_after_client']} · fixture restored={case['fixture_termios_restored']}")
    print("Valid E28 comparison; URI delivery was checked against raw attached-client PTY bytes.")


if __name__ == "__main__":
    main()
