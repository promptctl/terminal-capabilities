"""Offline replay for E29, including its explicit metadata correction."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
FOLDER = HERE.parent
EVIDENCE = FOLDER / "E29.json"
CORRECTION = FOLDER / "corrections/E29-metadata.json"
ORIGINAL = FOLDER / "corrections/E29-original.json"
ORIGINAL_COLLECTOR = FOLDER / "corrections/collect-E29-original.py"
CURRENT_COLLECTOR = FOLDER / "collect.py"
COLOR_SPEC = "--color=fg:green,hl:red,prompt:blue,info:yellow"
CLI_SETTINGS = {
    "auto-absent": (None, "xterm-256color", "auto"),
    "auto-empty": ("", "xterm-256color", "auto"),
    "auto-zero": ("0", "xterm-256color", "auto"),
    "auto-one": ("1", "xterm-256color", "auto"),
    "auto-stale-dumb": (None, "dumb", "auto"),
    "always-over-no-color": ("1", "xterm-256color", "always"),
    "never-explicit": (None, "xterm-256color", "never"),
    "always-stale-dumb": (None, "dumb", "always"),
}
FZF_SETTINGS = {
    "default-absent": (None, "xterm-256color", None, [], "reset"),
    "default-empty": ("", "xterm-256color", None, [], "reset"),
    "default-zero": ("0", "xterm-256color", None, [], "reset"),
    "default-one": ("1", "xterm-256color", None, [], "reset"),
    "default-stale-dumb": (None, "dumb", None, [], "reset"),
    "forced-default": (None, "xterm-256color", COLOR_SPEC, [], "reset"),
    "forced-default-denied": (None, "xterm-256color", COLOR_SPEC, ["--no-color"], "reset"),
    "forced-stale-dumb": (None, "dumb", COLOR_SPEC, [], "reset"),
    "silent-query": (None, "xterm-256color", None, [], "silence"),
}
CPR_QUERY = b"\x1b[6n"
CPR_REPLY = b"\x1b[1;1R"
MODE_QUERY = b"\x1b[?2004$p"
MODE_RESET = b"\x1b[?2004;2$y"
COLOR_PARAMS = set(range(30, 38)) | {38, 40, 41, 42, 43, 44, 45, 46, 47, 48, 58} | set(range(90, 98)) | set(range(100, 108))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sgr_codes(data):
    return [m.decode("ascii", "replace") for m in re.findall(rb"\x1b\[([0-9;:]*)m", data)]


def has_color(codes):
    return any(any(part.isdigit() and int(part) in COLOR_PARAMS for part in code.split(";")) for code in codes)


def verify_publication(published, correction, original, original_collector, current_collector):
    # [LAW:verifiable-goals] The erratum changed metadata only. Check actual captures independently.
    data = json.loads(published)
    controls = data["controls"]
    errors = []

    def need(ok, message):
        if not ok:
            errors.append(message)

    need(data.get("recorder_sha256") == digest(original_collector), "original recorder digest mismatch")
    need(digest(original) == correction.get("original_record_sha256"), "correction source digest mismatch")
    need(digest(published) == correction.get("corrected_record_sha256"), "corrected record digest mismatch")
    need(correction.get("original_recorder_sha256") == data.get("recorder_sha256"), "correction recorder provenance mismatch")
    need(correction.get("corrected_field") == "controls.no_terminal_responses" and correction.get("original_value") is True and correction.get("corrected_value") is False, "incorrect metadata correction")
    need(digest(current_collector) == correction.get("corrected_collector_sha256"), "current collector correction digest mismatch")

    response_prov = controls.get("terminal_response_provenance", {})
    need(response_prov.get("response_source") == correction.get("provenance", {}).get("response_origin"), "terminal response source correction missing")
    need(data.get("metadata_correction") == "corrections/E29-metadata.json", "metadata correction link missing")

    old = json.loads(original)
    need(old.get("controls", {}).get("no_terminal_responses") is True, "original metadata source does not match correction")
    need(data.get("recorder_sha256") == correction.get("original_recorder_sha256"), "recorded source digest changed")
    need(data["cli"] == old["cli"] and data["interactive"] == old["interactive"],
         "correction changed a recorded observation")
    return errors


def validate(data):
    """Independently interpret the measured rows in a historical or new record."""
    errors = []
    def need(ok, message):
        if not ok:
            errors.append(message)
    need(data.get("evidence") == "E29" and data.get("question") == "Q19.1", "wrong evidence or question")
    need(data.get("method") == "M19.8", "method is not the registered final revision")
    controls = data.get("controls", {})
    need(controls.get("synthetic_only") is True and controls.get("no_user_configuration") is True, "synthetic isolation control missing")
    need(controls.get("private_home") is True and controls.get("fzf_rows") == ["alpha", "beta"], "private fzf fixture mismatch")
    need(controls.get("fzf_size") == [80, 24], "fzf geometry changed")
    need(controls.get("no_terminal_responses") is False, "corrected response metadata still says no responses")
    need(bool(data.get("provenance", {}).get("platform")), "platform provenance missing")

    cli = data.get("cli", [])
    need({c.get("name") for c in cli} == CLI_SETTINGS.keys() and len(cli) == len(CLI_SETTINGS), "CLI case matrix incomplete")
    for case in cli:
        setting = CLI_SETTINGS.get(case.get("name"))
        if setting is not None:
            no_color, term, color = setting
            need(case.get("settings") == {"NO_COLOR": no_color, "TERM": term, "color_flag": color}, f"CLI {case.get('name')}: registered settings differ")
            need(case.get("arguments") == ["--no-heading", "--line-number", "--passthru", f"--color={color}"], f"CLI {case.get('name')}: operation differs")
        try:
            out = bytes.fromhex(case.get("stdout_hex", ""))
        except ValueError:
            out = b""
        codes = sgr_codes(out)
        need(case.get("exit") == 0, f"CLI {case.get('name')}: nonzero exit")
        need(b"needle" in out and b"SAFE_CONTROL" in out, f"CLI {case.get('name')}: content control failed")
        need(case.get("match_control") is True and case.get("neighbor_control") is True, f"CLI {case.get('name')}: control summary disagrees")
        need(codes == case.get("sgr_codes") and has_color(codes) is case.get("color_sgr"), f"CLI {case.get('name')}: color summary disagrees with bytes")
        need(case.get("settings", {}).get("TERM") in ("xterm-256color", "dumb"), f"CLI {case.get('name')}: terminal setting missing")
        need(case.get("elapsed_ns", 0) > 0 and len(case.get("binary_sha256", "")) == 64, f"CLI {case.get('name')}: provenance/timing missing")

    interactive = data.get("interactive", [])
    need({c.get("name") for c in interactive} == FZF_SETTINGS.keys() and len(interactive) == len(FZF_SETTINGS), "interactive case matrix incomplete")
    by_name = {c.get("name"): c for c in interactive}
    for case in interactive:
        name = case.get("name")
        settings = FZF_SETTINGS.get(name)
        if settings is not None:
            no_color, term, default_opts, extra_args, response_policy = settings
            need(case.get("settings", {}).get("NO_COLOR") == no_color and case.get("settings", {}).get("TERM") == term, f"fzf {name}: registered settings differ")
            need(case.get("settings", {}).get("FZF_DEFAULT_OPTS") == default_opts and case.get("response_policy") == response_policy, f"fzf {name}: registered default or response policy differs")
            need(case.get("arguments") == ["--no-multi", *extra_args], f"fzf {name}: explicit arguments differ")
        try:
            ui = bytes.fromhex(case.get("pty_output_hex", ""))
            selected = bytes.fromhex(case.get("stdout_hex", ""))
        except ValueError:
            ui, selected = b"", b""
        codes = sgr_codes(ui)
        need(case.get("exit") == 0 and case.get("wrapper_error") is None, f"fzf {name}: application/setup failed")
        need(selected == b"alpha\n" and case.get("selected") == "alpha", f"fzf {name}: selected-content control failed")
        need(case.get("screen_control") is True and b"alpha" in ui and b"beta" in ui, f"fzf {name}: rows not observed")
        need(case.get("rows_seen_before_enter") is True, f"fzf {name}: selection preceded row control")
        need(case.get("query_observed") is True and case.get("decrqm_queries") == ["2004"], f"fzf {name}: status query missing")
        need(case.get("cpr_query_count") == 2 and ui.count(CPR_QUERY) == 2, f"fzf {name}: cursor query control mismatch")
        policy = case.get("response_policy")
        events = case.get("terminal_responses_sent", [])
        expected = [{"query_hex": CPR_QUERY.hex(), "reply_hex": CPR_REPLY.hex()}] * 2
        if policy == "reset":
            expected.append({"query_hex": MODE_QUERY.hex(), "reply_hex": MODE_RESET.hex()})
        need(events == expected, f"fzf {name}: response policy or ordered replies mismatch")
        need(MODE_QUERY in ui and b"\x1b[?2004h" in ui and b"\x1b[?2004l" in ui, f"fzf {name}: mode lifecycle bytes missing")
        need(codes == case.get("sgr_codes") and has_color(codes) is case.get("color_sgr"), f"fzf {name}: color summary disagrees with PTY bytes")
        need(isinstance(case.get("termios_changed_fields"), list) and
             isinstance(case.get("termios_pendin_after"), bool), f"fzf {name}: missing PTY state after exit")
        need(case.get("termios_restored") is True, f"fzf {name}: fixture not restored")
        need(case.get("elapsed_ns", 0) > 0 and len(case.get("binary_sha256", "")) == 64, f"fzf {name}: provenance/timing missing")
    silence = by_name.get("silent-query", {})
    need(silence.get("response_policy") == "silence" and all(e.get("query_hex") != MODE_QUERY.hex() for e in silence.get("terminal_responses_sent", [])), "silence case received a mode answer")
    for case in interactive:
        need(case.get("settings", {}).get("FZF_DEFAULT_OPTS_FILE") == "empty private file", f"fzf {case.get('name')}: user config isolation missing")
    return errors


def summarize(data):
    for series in ("cli", "interactive"):
        for row in data[series]:
            output = "stdout_hex" if series == "cli" else "pty_output_hex"
            colour = has_color(sgr_codes(bytes.fromhex(row[output])))
            state = "" if series == "cli" else f" · PENDIN {row['termios_pendin_after']} · {len(row['terminal_responses_sent'])} replies"
            yield f"{row['version']} · {row['name']} · colour {colour}{state}"


def main():
    if len(sys.argv) > 2:
        raise SystemExit("usage: read.py [E29.json]")
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else EVIDENCE
    payload = path.read_bytes()
    data = json.loads(payload)
    errors = validate(data)
    if path.resolve() == EVIDENCE.resolve():
        errors.extend(verify_publication(payload, json.loads(CORRECTION.read_bytes()),
                                         ORIGINAL.read_bytes(), ORIGINAL_COLLECTOR.read_bytes(),
                                         CURRENT_COLLECTOR.read_bytes()))
    elif data.get("recorder_sha256") != digest(CURRENT_COLLECTOR.read_bytes()):
        errors.append("new record does not identify the current recorder")
    if errors:
        raise SystemExit("INVALID\n" + "\n".join("- " + e for e in errors))
    print("\n".join(summarize(data)))


if __name__ == "__main__":
    main()
