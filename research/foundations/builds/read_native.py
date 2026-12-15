"""Offline M07.4 replay for native tmux hyperlink feature evidence."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = b"https://synthetic.invalid/id"
OPEN = re.compile(rb"\x1b\]8;id=([^;]+);" + re.escape(URL) + rb"\x1b\\")
FRAME = b"\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\ SAFE_CONTROL\r\n"
EXPECTED = {("3.3a", "default"), ("3.3a", "hyperlinks"),
            ("3.4", "default"), ("3.4", "hyperlinks")}


def has_osc8(raw):
    match = OPEN.search(raw)
    if not match:
        return False
    tail = raw[match.end():]
    text = tail.find(b"LINK")
    close = tail.find(b"\x1b]8;;\x1b\\")
    return text >= 0 and close > text


def validate(data, base=HERE):
    errors = []

    def need(ok, message):
        if not ok:
            errors.append(message)

    need(data.get("question") == "Q07.1", "wrong research question")
    need(data.get("method") == "M07.4", "wrong method")
    need(data.get("protocol_revision") == "M07.4-r1", "missing evaluation amendment")
    recorder = base / "native.py"
    need(hashlib.sha256(recorder.read_bytes()).hexdigest() == data.get("recorder_sha256"),
         "current replay recorder digest mismatch")
    corr = data.get("capture_correction", {})
    if corr:
        initial = base / "failed/native-first.json"
        need(initial.is_file() and hashlib.sha256(initial.read_bytes()).hexdigest() == corr.get("source_capture_sha256"),
             "preserved first capture digest mismatch")
        need(corr.get("source_recorder_sha256") == data.get("capture_recorder_sha256"),
             "source recorder provenance mismatch")
        need(corr.get("derived_without_live_rerun") is True, "correction provenance missing")
    else:
        need(data.get("recorder_sha256") == data.get("capture_recorder_sha256", data.get("recorder_sha256")),
             "fresh capture recorder provenance mismatch")
    controls = data.get("controls", {})
    need(controls.get("synthetic_only") is True, "synthetic-only control missing")
    need(controls.get("description") == "xterm-256color", "terminal description changed")
    need(controls.get("actual_attached_client_pty") is True, "actual attached client PTY missing")
    need(controls.get("passthrough") is False, "stimulus used passthrough")
    try:
        frame = bytes.fromhex(controls.get("frame_hex", ""))
    except ValueError:
        frame = b""
    need(frame == FRAME, "literal plain OSC 8 frame or neighboring control changed")
    need(bool(re.fullmatch(r"[0-9a-f]{64}", controls.get("terminfo_sha256", ""))),
         "description record identity missing")
    cases = data.get("cases")
    need(isinstance(cases, list) and len(cases) == 4, "four-case comparison incomplete")
    seen = set()
    accepted = []
    excluded = []
    for case in cases if isinstance(cases, list) else []:
        version = case.get("version", "").removeprefix("tmux ")
        request = case.get("feature_requested")
        key = (version, request)
        need(key in EXPECTED and key not in seen, "unknown or duplicate build/feature case")
        seen.add(key)
        if key not in EXPECTED:
            continue
        report = case.get("client_report", "")
        pieces = report.split("|", 3)
        features = pieces[3].split(",") if len(pieces) == 4 else []
        need(len(pieces) == 4 and pieces[:3] == ["xterm-256color", "80", "24"],
             f"{key}: attached-client feature report incomplete or description/geometry differs")
        need(case.get("observed_client_features") == features, f"{key}: feature readback stale")
        need(case.get("feature_applied") is ("hyperlinks" in features), f"{key}: applied-feature summary stale")
        eligible = request == "default" or case.get("feature_applied") is True
        need(case.get("delivery_eligible") is eligible, f"{key}: eligibility summary stale")
        need(case.get("feature_control_failure") == (None if eligible else
             "requested hyperlinks absent from attached-client feature report"), f"{key}: failed control not retained")
        need(case.get("term") == "xterm-256color" and case.get("geometry") == [80, 24], f"{key}: client conditions differ")
        need(case.get("configuration") == {"status": "off", "titles": "off",
             "default_terminal": "xterm-256color", "allow_passthrough": "unset"}, f"{key}: configuration differs")
        need(bool(re.fullmatch(r"[0-9a-f]{64}", case.get("config_sha256", ""))), f"{key}: config identity missing")
        need(bool(re.fullmatch(r"[0-9a-f]{64}", case.get("binary_sha256", ""))), f"{key}: binary identity missing")
        need(case.get("input_frame_hex") == frame.hex() and case.get("pane_input_bytes") == len(frame), f"{key}: pane input incomplete")
        need(case.get("control_delivered") is True, f"{key}: adjacent control absent")
        need(case.get("client_exit") == 0, f"{key}: client exit failed")
        need(case.get("fixture_restored") is True and case.get("server_cleaned") is True, f"{key}: cleanup failed")
        need(isinstance(case.get("termios_changed_fields"), list) and type(case.get("pendin_after_client")) is bool,
             f"{key}: PTY cleanup state missing")
        need(case.get("capture_window_ms") == 500 and case.get("response_elapsed_ns", 0) > 0 and case.get("elapsed_ns", 0) > 0,
             f"{key}: timing missing")
        try:
            output = bytes.fromhex(case.get("output_hex", ""))
        except ValueError:
            output = b""
        observed = has_osc8(output)
        need(case.get("osc8_delivered") is observed, f"{key}: delivery summary contradicts raw bytes")
        need(b"SAFE_CONTROL" in output, f"{key}: raw neighboring control absent")
        need(b"LINK" in output, f"{key}: test label absent from attached-client output")
        if eligible:
            accepted.append((version, request, observed))
        else:
            excluded.append((version, request))
    need(seen == EXPECTED, "expected four build/feature cases not all present")
    if isinstance(cases, list):
        for version in ("3.3a", "3.4"):
            ids = {(c.get("binary_sha256"), c.get("config_sha256")) for c in cases
                   if c.get("version", "").removeprefix("tmux ") == version}
            need(len(ids) == 1 and all(next(iter(ids), (None, None))),
                 f"{version}: build/config changed across feature conditions")
    prov = data.get("provenance", {})
    for version in ("3.3a", "3.4"):
        need(prov.get(f"tmux_{version}_url", "").startswith("https://github.com/tmux/tmux/releases/download/"),
             f"{version}: official release URL missing")
        need(bool(re.fullmatch(r"[0-9a-f]{64}", prov.get(f"tmux_{version}_tar_sha256", ""))),
             f"{version}: source archive digest missing")
    return errors, accepted, excluded


def main():
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "E28c.json"
    data = json.loads(path.read_text())
    errors, accepted, excluded = validate(data, HERE)
    if errors:
        raise SystemExit("INVALID\n" + "\n".join("- " + error for error in errors))
    for version, request, outcome in accepted:
        print(f"tmux {version} requested={request}: OSC 8 {'delivered' if outcome else 'not delivered'}")
    for version, request in excluded:
        print(f"tmux {version} requested={request}: excluded because the client did not report hyperlinks")
    print("Valid native-feature evidence; outcomes were derived from raw attached-client PTY bytes.")


if __name__ == "__main__":
    main()
