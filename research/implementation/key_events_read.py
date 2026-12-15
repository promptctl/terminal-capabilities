"""Offline replay of E61 key events and its retained E18/E19/E31c controls."""
import json
from pathlib import Path
import sys

MODES = {"legacy": ("", ""), "modifyOtherKeys": ("1b5b3e343b326d", "1b5b3e343b306d"),
         "csi_u": ("1b5b3e3175", "1b5b3c75"), "kitty_events": ("1b5b3e3375", "1b5b3c75")}
EVENTS = {"plain_x", "escape", "ctrl_c", "altgr_e", "shifted_punctuation", "repeat_a"}
INJECTED = {"altgr_e": "e282ac", "shifted_punctuation": "21"}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def outcome(attempt):
    if attempt.get("source") != "kitty-send-key-synthetic":
        return "injected-control"
    if not attempt.get("raw_hex"):
        return "no-host-bytes"
    if attempt.get("callbacks"):
        return "public-event"
    return "wire-only"


def _reply_hex(probe):
    raw = bytes.fromhex(probe["reply_hex"])
    if not raw:
        return None
    require(raw in (b"\x1b[?0u", b"\x1b[?1u", b"\x1b[?2u", b"\x1b[?3u", b"\x1b[?4u"),
            "keyboard protocol query reply is malformed")
    return raw


def _run(run, route):
    child = run.get("child", {})
    require(run.get("host_exit") == 0 and run.get("removed") is True and "failure" not in child,
            f"{route} host or child control failed")
    require(child.get("route") == route and child.get("grid") == [80, 24] and child.get("app_ready") is True,
            f"{route} endpoint or geometry control failed")
    require(child.get("warmup", {}).get("reply_hex") == "1b5b333b3752", f"{route} cursor startup failed")
    require("PRIMARY-E61" in child.get("primary_before", "") and "KEY EVENTS E61" in child.get("alternate_before", ""),
            f"{route} screen markers failed")
    before, after = _reply_hex(child["query_only"]), _reply_hex(child["query_only_after"])
    require(before == after and child.get("query_only_unchanged") is True, f"{route} query changed keyboard mode")
    require(outcome(child["events"]["legacy_control"]) == "public-event", f"{route} legacy x control failed")
    baseline = before.hex() if before else None
    modes = child.get("modes", {})
    require(set(modes) == set(MODES), f"{route} mode matrix incomplete")
    interpreted = {}
    for name, (enable, reset) in MODES.items():
        mode = modes[name]
        require(mode.get("enable_hex") == enable and mode.get("reset_hex") == reset,
                f"{route}/{name} mode stimulus changed")
        mode_before, mode_after = _reply_hex(mode["before"]), _reply_hex(mode["after_reset"])
        require((mode_before.hex() if mode_before else None) == baseline, f"{route}/{name} baseline mode differs")
        require((mode_after.hex() if mode_after else None) == baseline, f"{route}/{name} mode was not restored")
        attempts = mode.get("events", {})
        require(set(attempts) == EVENTS, f"{route}/{name} key matrix incomplete")
        interpreted[name] = {}
        for event, attempt in attempts.items():
            state = outcome(attempt)
            require(attempt.get("callbacks_after", 0) - attempt.get("callbacks_before", 0) == len(attempt.get("callbacks", [])),
                    f"{route}/{name}/{event} callback counts disagree")
            if state == "no-host-bytes":
                injection = attempt.get("injected_control", {})
                require(injection.get("source") == "kitty-send-text-injected" and injection.get("raw_hex"),
                        f"{route}/{name}/{event} missing injected parser control")
                require(injection["raw_hex"] == injection.get("sent_hex", INJECTED.get(event)),
                        f"{route}/{name}/{event} injected bytes changed")
            callbacks = attempt.get("callbacks", [])
            phases = [row.get("key", {}).get("eventType", "press") for row in callbacks]
            interpreted[name][event] = {"outcome": state, "wire_received": bool(attempt.get("raw_hex")),
                                        "callback_count": len(callbacks), "phases": phases}
        if name == "modifyOtherKeys":
            require(mode.get("modify_before", {}).get("sent_hex") == "1b5b3f342470" and
                    mode.get("modify_after_enable", {}).get("sent_hex") == "1b5b3f342470" and
                    mode.get("modify_after_reset", {}).get("sent_hex") == "1b5b3f342470",
                    f"{route} modifyOtherKeys mode queries missing")
        if name == "kitty_events":
            dropped = mode.get("drop_proxy", {})
            if dropped.get("attempted"):
                target = dropped.get("target_release_hex", "")
                trial = dropped.get("dropped_trial", {})
                require(target and trial.get("dropped_hex") == target and
                        trial.get("forwarded_hex") == trial.get("raw_hex", "").replace(target, "", 1),
                        f"{route} drop proxy changed bytes other than its named release")
                require(dropped.get("injected_release_control", {}).get("raw_hex") == target,
                        f"{route} dropped release injection control failed")
                interpreted[name]["drop_proxy"] = "release removed at the relay; injected release retained separately"
            else:
                interpreted[name]["drop_proxy"] = "no release variant captured; drop outcome unknown"
    life = child.get("lifecycle", {})
    require(life.get("suspended") is True and "PRIMARY-E61" in life.get("screen_during_suspend", ""),
            f"{route} suspend did not restore original screen")
    require(_reply_hex(life["mode_during_suspend"]) == before, f"{route} mode not restored during suspend")
    require(life.get("resumed") is True and "KEY EVENTS E61" in life.get("screen_after_resume", ""),
            f"{route} app screen did not resume")
    resumed = _reply_hex(life["mode_after_resume"])
    if before is not None:
        require(resumed == b"\x1b[?3u", f"{route} mode not re-enabled after resume")
    else:
        require(resumed is None, f"{route} unanswered mode query unexpectedly replied")
    require(child.get("app_exit") == 0 and isinstance(child.get("termios_restored"), bool) and
            child.get("successor_ok") is True and child.get("successor_hex") == b"NEXT\n".hex(),
            f"{route} app cleanup or successor input failed")
    require(child.get("stderr_hex") == "1b5b3f323568", f"{route} stderr cursor-restore output changed")
    require(_reply_hex(child["mode_after_exit"]) == before and child.get("restored_screen") is True and
            "PRIMARY-E61" in child.get("primary_after", ""), f"{route} original screen or mode was not restored")
    require(child.get("physical_input_attempted") is False, f"{route} physical input attribution changed")
    app_events = child.get("public_events", [])
    require(bool(app_events), f"{route} public event callback stream missing")
    return {"route": route, "query_only": before.hex() if before else "unanswered", "modes": interpreted,
            "lifecycle": {"suspend": True, "resume": True, "cancel": True, "original_screen_restored": True,
                          "termios_restored": child.get("termios_restored"), "successor": child["successor_hex"]},
            "public_callback_count": len(app_events), "stderr_hex": child.get("stderr_hex", "")}


def _event(row, name):
    matches = [value for timestamp, kind, value in row["events"] if kind == name]
    require(len(matches) == 1, f"E31c missing {name}")
    return bytes.fromhex(matches[0])


def read_prior(e18, e19, e31c):
    a, b = e18["child"]["cases"], e19["child"]["cases"]
    require(e18["child"]["restored"] and a["prompt"]["restored"] and a["held"]["restored"], "E18 restore control failed")
    require(_event(a["prompt"], "response") == _event(a["held"], "response") == b"\x1b[?0u", "E18 zero reply changed")
    require(_event(a["prompt"], "active") == b"\x1b[?1u" and _event(a["held"], "active") == b"\x1b[?0u",
            "E18 active-mode contrast missing")
    require(a["prompt"]["app"]["keys"] == a["held"]["app"]["keys"] == [{"input": "x", "ctrl": False, "meta": False}],
            "E18 public x control changed")
    c = e19["child"]["cases"]
    require(e19["child"]["restored"] and c["echo"]["restored"] and c["quiet"]["restored"], "E19 restore control failed")
    for case in c.values():
        require(case["app"]["keys"] == [{"input": "x", "ctrl": False, "meta": False}], "E19 public x control changed")
    echo_out = b"".join(bytes.fromhex(value) for _, kind, value in c["echo"]["events"] if kind == "output")
    quiet_out = b"".join(bytes.fromhex(value) for _, kind, value in c["quiet"]["events"] if kind == "output")
    require(b"^[[?0u" in echo_out and b"^[[?0u" not in quiet_out, "E19 echo distinction missing")
    require(c["echo"]["lflag_delta"] == 0 and c["quiet"]["lflag_delta"] == 8, "E19 ECHO control changed")

    runs = e31c["runs"]
    late, stale = runs["direct-late"]["child"], runs["direct-stale"]["child"]
    require(late["restored"] and stale["restored"] and late["app"]["keys"] == stale["app"]["keys"] ==
            [{"input": "a", "ctrl": True, "meta": False}, {"input": "x", "ctrl": False, "meta": False}],
            "E31c normalized Ctrl+A/x control changed")
    require(_event(late, "active") == b"\x1b[?0u" and _event(stale, "active") == b"\x1b[?1u",
            "E31c active mode contrast missing")
    require(_event(late, "host-ctrl+a") == b"\x01" and _event(stale, "host-ctrl+a") == b"\x1b[97;5u",
            "E31c host Ctrl+A encodings changed")
    for row in (late, stale):
        require(row["stderr"] == "1b5b3f323568" and row["next_visible"] and row["echo_visible"],
                "E31c stderr or successor echo control changed")
        require(_event(row, "read") == b"\x1b[?0uNEXT\n", "E31c successor input changed")
    return {"E18": "same zero reply, different active mode, same public x", "E19": "echoed reply bytes differ, same public x",
            "E31c": "same normalized Ctrl+A/x, distinct host Ctrl+A bytes and active mode, answer reaches successor"}


def _legacy_proxy(record, route):
    child = record["runs"][route]["child"]
    trial = child["modes"]["legacy"]["drop_proxy"]
    target = trial.get("target_hex", "")
    control, dropped, injected = trial.get("control", {}), trial.get("dropped_trial", {}), trial.get("injected_control", {})
    require(target and control.get("raw_hex") == target and control.get("callbacks"),
            f"{route} legacy Ctrl+C proxy control failed")
    require(dropped.get("raw_hex") == target and dropped.get("dropped_hex") == target and
            dropped.get("forwarded_hex") == "" and not dropped.get("callbacks"),
            f"{route} proxy did not suppress only the named Ctrl+C variant")
    require(injected.get("raw_hex") == target and injected.get("callbacks"),
            f"{route} injected Ctrl+C parser control failed")
    return {"event": "Ctrl+C", "target_hex": target, "dropped_callback_count": len(dropped["callbacks"]),
            "injected_callback_count": len(injected["callbacks"])}


def _termios_cleanup(record, route):
    child = record["runs"][route]["child"]
    require(child.get("termios_substantive_flags_restored") is True,
            f"{route} substantive terminal flags were not restored by collector")
    initial, final = child["termios_initial"], child["termios_final"]
    require(initial["iflag"] == final["iflag"] and initial["oflag"] == final["oflag"] and
            initial["cflag"] == final["cflag"] and (initial["lflag"] ^ final["lflag"]) == 536870912,
            f"{route} final terminal flags differ beyond the PENDIN queue bit")
    framework = child.get("termios_after_app")
    sampled_after_app = child.get("app_exit") is not None
    return {"substantive_flags_restored": True, "full_termios_equal": child["termios_restored"],
            "pre_cleanup_flags_observed_after_app": sampled_after_app,
            "app_left_substantive_flags_changed": (bool(framework and
                (framework["iflag"], framework["oflag"], framework["lflag"])
                != (initial["iflag"], initial["oflag"], initial["lflag"])) if sampled_after_app else None)}


def read(record, e18, e19, e31c, proxy_record=None, termios_record=None):
    require(record.get("question") == "Q17.1" and record.get("method") == "M17.2", "wrong evidence registration")
    require("kitty" in record.get("kitty", "") and record.get("grid") == [80, 24], "Kitty build or geometry missing")
    require(set(record.get("runs", {})) == {"direct", "tmux"}, "direct/pane route comparison incomplete")
    routes = {route: _run(run, route) for route, run in record["runs"].items()}
    proxy = {"direct": "Kitty release filter in E61d"}
    if proxy_record is not None:
        require(proxy_record.get("question") == "Q17.1" and proxy_record.get("method") == "M17.2",
                "proxy supplement registration changed")
        proxy["tmux"] = _legacy_proxy(proxy_record, "tmux")
    termios = {}
    if termios_record is not None:
        termios = {route: _termios_cleanup(termios_record, route) for route in ("direct", "tmux")}
        routes["direct"]["lifecycle"]["termios_cleanup"] = termios["direct"]
        routes["tmux"]["lifecycle"]["termios_cleanup"] = termios["tmux"]
    controls = read_prior(e18, e19, e31c)
    return {"evidence": "E61d", "routes": routes, "proxy_supplement": proxy,
            "termios_supplement": termios, "prior_controls": controls,
            "scope": "Kitty 0.51.1, Ink 8.0.0, React 19.3.1, these two 80x24 local paths",
            "limits": ["Kitty send-key is targeted synthetic input", "send-text is injected bytes",
                       "physical layout and physical keyboard input were not measured",
                       "AltGr/repeat are reported only where raw bytes and public callbacks prove them",
                       "direct E61d retained only a full-termios equality flag; E61g direct failed before app startup",
                       "tmux keyboard mode queries were unanswered, so its active mode remains unknown"]}


if __name__ == "__main__":
    path = Path(sys.argv[1])
    base = Path(__file__).parents[1]
    records = [json.loads(path.read_bytes()),
               json.loads((base / "evidence/E18.json").read_bytes()),
               json.loads((base / "evidence/E19.json").read_bytes()),
               json.loads((base / "foundations/input/E31c.json").read_bytes())]
    proxy = json.loads((base / "evidence/E61g.json").read_bytes())
    termios = json.loads((base / "evidence/E61g.json").read_bytes())
    print(json.dumps(read(*records, proxy_record=proxy, termios_record=termios), ensure_ascii=False, sort_keys=True))
