"""Read and validate the retained ZLE/fzf handoff record offline."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
EXPECTED = {
    "accept-forward": ("accept", "forward", "prefixbravoA\x01B", "bravo"),
    "cancel-forward": ("cancel", "forward", "prefixA\x01B", ""),
    "interrupt-forward": ("interrupt", "forward", "prefixA\x01B", ""),
    "accept-withhold": ("accept", "withhold", "BprefixbravoA", "bravo"),
    "cancel-withhold": ("cancel", "withhold", "BprefixA", ""),
    "interrupt-withhold": ("interrupt", "withhold", "BprefixA", ""),
    "omit-required-paste": ("accept", "forward", "prefixbvoltA\x01B", "bvolt"),
}
MODE_QUERY = b"\x1b[?2004$p"
MODE_REPORTS = (b"\x1b[?2004;0$y", b"\x1b[?2004;1$y", b"\x1b[?2004;2$y")
MODE_COMMAND = re.compile(rb"\x1b\[\?(2004|25|47|1047|1049)([hl])")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_case(case):
    case_id = case["id"]
    require(case_id in EXPECTED, f"Unexpected case {case_id}")
    outcome, treatment, accepted, selected = EXPECTED[case_id]
    require((case["picker_outcome"], case["report_treatment"]) == (outcome, treatment),
            f"Wrong comparison assignment for {case_id}")
    require(case.get("failure") is None, f"Failed attempt is in E30: {case_id}")
    require(type(case["output_hex"]) is str and re.fullmatch(r"(?:[0-9a-f]{2})*", case["output_hex"]),
            f"Invalid retained PTY output for {case_id}")
    require(case["natural_silence_baseline"]["mode_query_count"] == 0
            and case["natural_silence_baseline"]["mode_report_count"] == 0
            and case["natural_silence_baseline"]["query_count"] == 0,
            f"The pre-widget no-query control was not silent for {case_id}")
    require(case["engine_before_widget"]["bracketed_paste"] is True,
            f"ZLE did not set paste mode before fzf in {case_id}")
    require(case["termios_returned_to_zle"] is True,
            f"The shell PTY settings changed across picker return in {case_id}")
    require(case["cursor_restored_by_picker"] is True,
            f"Cursor or screen state was not restored in {case_id}")
    require(case["engine_after_picker"]["bracketed_paste"] is (treatment == "forward"),
            f"Unexpected terminal paste state after fzf in {case_id}")
    require(case["engine_after_picker"]["cursor_hidden"] is False
            and case["engine_after_picker"]["buffer"] == "normal",
            f"The terminal did not return to its visible normal screen in {case_id}")
    require(case["termios_before_fixture_reset"] == case["termios_before_exit"],
            f"No termios snapshot was retained before fixture reset for {case_id}")
    require(case["termios_after_owner_exit"] == "unreadable after controlling session exit",
            f"Unexpected post-exit termios claim for {case_id}")
    require(case["shell_exit"] == 0, f"The synthetic zsh owner did not exit cleanly in {case_id}")

    output_events = [event for event in case["events"] if event["kind"] == "output"]
    require(output_events, f"No PTY output retained for {case_id}")
    require("".join(event["hex"] for event in output_events) == case["output_hex"],
            f"Ordered PTY output differs from event stream in {case_id}")
    previous_ns = -1
    for event in case["events"]:
        require(type(event["ns"]) is int and event["ns"] >= previous_ns,
                f"Event order moved backwards in {case_id}")
        previous_ns = event["ns"]
        if event["kind"] == "output":
            raw = bytes.fromhex(event["hex"])
            commands = [{"mode": int(match.group(1)),
                         "action": "set" if match.group(2) == b"h" else "reset"}
                        for match in MODE_COMMAND.finditer(raw)]
            require(commands == event["mode_commands"], f"Mode-command log differs from PTY bytes in {case_id}")

    query_events = [event for event in output_events if event["phase"] == "fzf-query"]
    require(sum(bytes.fromhex(event["hex"]).count(MODE_QUERY) for event in query_events) == 1,
            f"fzf did not issue exactly one mode query in {case_id}")
    replies = [event for event in case["events"] if event["kind"] == "terminal_reply"
               and event["phase"] == "fzf-query"]
    require(len(replies) == 1, f"The query's terminal response was not observed in {case_id}")
    reply = replies[0]
    generated, sent, withheld = (bytes.fromhex(reply[key]) for key in
                                 ("generated_hex", "sent_hex", "withheld_hex"))
    require(sum(generated.count(value) for value in MODE_REPORTS) == 1,
            f"The terminal did not generate one complete mode report in {case_id}")
    if treatment == "forward":
        require(sent == generated and not withheld, f"A forwarded response was altered in {case_id}")
    else:
        require(sum(withheld.count(value) for value in MODE_REPORTS) == 1
                and any(sent == generated.replace(value, b"", 1) for value in MODE_REPORTS
                        if value in withheld),
                f"The withheld response was not isolated in {case_id}")

    paste_events = [event for event in case["events"] if event["kind"] == "paste"
                    and event["phase"] == "zle-resumed"]
    require(len(paste_events) == 1 and bytes.fromhex(paste_events[0]["text_hex"]) == b"A\x01B",
            f"Missing synthetic post-widget paste in {case_id}")
    paste = paste_events[0]
    expected_encoding = (b"\x1b[200~A\x01B\x1b[201~" if paste["mode_before"]
                         else b"A\x01B")
    require(bytes.fromhex(paste["encoded_hex"]) == expected_encoding,
            f"Paste framing did not follow the independently parsed mode in {case_id}")
    require(bytes.fromhex(case["accepted_hex"]).decode("latin1") == accepted,
            f"Actual ZLE accepted a different line in {case_id}")
    require(bytes.fromhex(case["selected_hex"]).decode("ascii") == selected,
            f"fzf returned a different synthetic row in {case_id}")
    expected_status = "0" if outcome == "accept" else "130"
    require(case["fzf_status"] == expected_status,
            f"fzf status does not match the intended exit in {case_id}")
    return {
        "id": case_id, "outcome": outcome, "report": treatment,
        "terminal_mode_after_picker": "set" if case["engine_after_picker"]["bracketed_paste"] else "reset",
        "post_widget_paste": "bracketed" if paste["mode_before"] else "plain",
        "selected": selected or "none", "accepted_hex": case["accepted_hex"],
        "termios_same_on_zle_return": case["termios_returned_to_zle"],
        "cursor_and_screen_restored": case["cursor_restored_by_picker"],
    }


def summary(record):
    require((record.get("question"), record.get("method")) == ("Q14.1", "M14.1"),
            "Wrong question or method")
    require(record.get("synthetic_only") is True and record.get("failure") is None,
            "Record is failed or contains non-synthetic input")
    require(record["recorder_sha256"] == digest(HERE.with_name("collect.py")),
            "Recorder digest does not match E30")
    require(record["engine_sha256"] == digest(HERE.with_name("engine.mjs")),
            "Engine helper digest does not match E30")
    require(record["engine_package_sha256"] == digest(
        HERE.parents[2] / "display" / "node_modules" / "@xterm" / "headless" / "package.json"),
        "xterm.js package digest does not match E30")
    require(record["engine"] == "6.0.0" and record["geometry"] == [80, 24]
            and record["term"] == "xterm-256color", "Unexpected terminal engine or fixture")
    cases = record["cases"]
    require(len(cases) == len(EXPECTED) and {case["id"] for case in cases} == set(EXPECTED),
            "Missing or repeated comparison")
    require(record["engine_exit"] == 0, "xterm.js observer did not exit cleanly")
    return [validate_case(case) for case in cases]


def read(path):
    return summary(json.loads(Path(path).read_text()))


if __name__ == "__main__":
    for row in read(sys.argv[1]):
        accepted = bytes.fromhex(row["accepted_hex"]).decode("unicode_escape")
        print(f"{row['id']}: {row['outcome']} · report {row['report']} · mode {row['terminal_mode_after_picker']} · "
              f"next paste {row['post_widget_paste']} · selected {row['selected']} · accepted {accepted!r} · "
              f"termios same {row['termios_same_on_zle_return']} · cursor/screen restored {row['cursor_and_screen_restored']}")
