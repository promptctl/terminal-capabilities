"""Check E23 evidence and distinguish valid negatives from broken controls."""
import argparse
import hashlib
import json
import re
from pathlib import Path


QUESTION = "Q13.1"
METHOD = "M13.2"
PROBE_SCHEMA = "promptctl-linux-probe/1"
EVIDENCE_SCHEMA = "promptctl-linux-evidence/1"
EXPECTED_QUERIES = {
    "cursor_position": "1b5b366e",
    "device_attributes": "1b5b63",
    "terminal_version": "1b5b3e71",
    "foreground_color": "1b5d31303b3f1b5c",
    "background_color": "1b5d31313b3f1b5c",
    "unknown_private": "1b5d3939393b43382d636f6e74726f6c1b5c",
}
ALLOWED = {"observed", "silent", "not_attempted", "failed_setup", "invalid_control", "unchanged"}
RETAINED_EXPECTED = {
    "24.04": {"alacritty-direct", "gnome-terminal-direct", "vte-policy"},
    "26.04": {"alacritty-direct", "gnome-terminal-direct", "gnome-terminal-tmux",
              "ptyxis-tmux", "vte-policy"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_hex(value, field):
    require(isinstance(value, str) and len(value) % 2 == 0 and
            re.fullmatch(r"[0-9a-f]*", value) is not None, f"invalid hex in {field}")
    return bytes.fromhex(value)


def check_probe(probe, app, case):
    problems = []
    require(probe.get("evidence") == "E23" and probe.get("question") == QUESTION and
            probe.get("method") == METHOD and probe.get("schema") == PROBE_SCHEMA,
            f"wrong probe identity in {case}")
    require(probe.get("case") == case, f"case label mismatch in {case}")
    require(case.startswith(app + "-"), f"application and case do not match in {case}")
    require(re.fullmatch(r"[0-9a-f]{64}", probe.get("collector_sha256", "")) is not None,
            f"invalid child collector digest in {case}")
    require(isinstance(probe.get("source_versions"), dict) and
            isinstance(probe["source_versions"].get("distro"), dict),
            f"missing child source versions in {case}")
    require(isinstance(probe.get("host_markers_present"), dict) and
            all(type(value) is bool for value in probe["host_markers_present"].values()),
            f"raw or invalid host markers in {case}")
    require(isinstance(probe.get("fds"), dict) and set(probe["fds"]) == {"0", "1", "2"},
            f"missing fd topology in {case}")
    require(isinstance(probe.get("queries"), dict), f"missing query outcomes in {case}")
    for name, stimulus in EXPECTED_QUERIES.items():
        item = probe["queries"].get(name)
        if not isinstance(item, dict):
            problems.append(f"{case}: {name} absent")
            continue
        if item.get("status") not in ALLOWED:
            problems.append(f"{case}: {name} has unknown status")
        if item.get("status") in ("failed_setup", "invalid_control"):
            problems.append(f"{case}: {name} control is {item['status']}")
        if item.get("stimulus_hex") != stimulus:
            problems.append(f"{case}: {name} stimulus mismatch")
        try:
            response = valid_hex(item.get("response_hex"), f"{case}.{name}")
        except ValueError as error:
            problems.append(str(error))
            continue
        if item.get("status") == "observed" and not response:
            problems.append(f"{case}: {name} says observed without bytes")
        if item.get("status") == "silent" and response:
            problems.append(f"{case}: {name} says silent with bytes")
        if not isinstance(item.get("elapsed_ns"), int) or item["elapsed_ns"] < 0:
            problems.append(f"{case}: {name} has invalid timing")
    dsr = probe.get("queries", {}).get("cursor_position", {})
    try:
        dsr_bytes = valid_hex(dsr.get("response_hex", ""), f"{case}.cursor_position")
    except ValueError:
        dsr_bytes = b""
    positive_control = (dsr.get("status") == "observed" and
                        re.fullmatch(rb"\x1b\[[0-9]+;[0-9]+R", dsr_bytes) is not None)
    if not positive_control:
        problems.append(f"{case}: cursor-position positive control failed; query negatives unusable")

    before = probe.get("termios_before")
    after = probe.get("termios_after")
    restored = probe.get("termios_restored") is True and before == after
    if not restored:
        problems.append(f"{case}: termios restoration control failed")
    if probe.get("cleanup", {}).get("status") != "completed":
        problems.append(f"{case}: child cleanup incomplete")
    if probe.get("child_exit", {}).get("status") != "completed":
        problems.append(f"{case}: child exit was not complete")

    input_result = probe.get("ordinary_input", {})
    if input_result.get("status") == "observed" and input_result.get("response_hex") != "78":
        problems.append(f"{case}: ordinary input differs from controlled x")
    if input_result.get("status") not in ALLOWED:
        problems.append(f"{case}: ordinary input has unknown status")
    return {"positive_query_control": positive_control, "termios_restored": restored,
            "ordinary_input_status": input_result.get("status", "not_attempted"),
            "unknown_private_status": probe.get("queries", {}).get("unknown_private", {}).get("status"),
            "problems": problems}


def check_vte_policy(policy, evidence_path=None, verify_files=True):
    require(policy.get("schema") == "promptctl-vte-policy/1", "VTE policy record missing or malformed")
    require(isinstance(policy.get("vte_library_version"), str) and
            policy["vte_library_version"], "VTE engine version missing")
    require(policy.get("single_changed_property") == "allow_hyperlink" and
            policy.get("stimulus_target") == "https://example.org/vte-policy",
            "VTE policy contrast stimulus mismatch")
    rows = policy.get("runs")
    require(isinstance(rows, list) and len(rows) == 2, "VTE policy pair incomplete")
    require([row.get("allow_hyperlink_requested") for row in rows] == [False, True],
            "VTE policy settings not paired false then true")
    problems = []
    mode_outcomes = []
    link_outcomes = []
    for row in rows:
        setting = row["allow_hyperlink_requested"]
        if row.get("allow_hyperlink_readback") is not setting:
            problems.append(f"VTE allow_hyperlink={setting}: setting readback mismatch")
        if row.get("link_text_present") is not True:
            problems.append(f"VTE allow_hyperlink={setting}: visible link fixture missing")
        link_outcomes.append(row.get("link_target_at_cell"))
        link_query = row.get("link_query", {})
        if link_query.get("status") not in ALLOWED:
            problems.append(f"VTE allow_hyperlink={setting}: hyperlink query status invalid")
        if link_query.get("status") in ("failed_setup", "invalid_control"):
            problems.append(f"VTE allow_hyperlink={setting}: hyperlink query control failed")
        mode = row.get("mode", {})
        main_pixels = mode.get("main_before", {}).get("pixel_counts", {})
        alternate_pixels = mode.get("alternate", {}).get("pixel_counts", {})
        restored_pixels = mode.get("restored", {}).get("pixel_counts", {})
        if main_pixels.get("background_rgb_1b4d73", 0) <= 0:
            problems.append(f"VTE allow_hyperlink={setting}: main-screen raster control failed")
        if alternate_pixels.get("foreground_rgb_fabe46", 0) <= 0:
            problems.append(f"VTE allow_hyperlink={setting}: alternate-screen raster control failed")
        if (restored_pixels.get("background_rgb_1b4d73", 0) <= 0 or
                restored_pixels.get("foreground_rgb_fabe46", 0) != 0):
            problems.append(f"VTE allow_hyperlink={setting}: restored-screen raster control failed")
        controls = (mode.get("main_before_present") is True and
                    mode.get("alternate_present") is True and
                    mode.get("main_restored_present") is True and
                    mode.get("alternate_absent_after_restore") is True)
        if not controls:
            problems.append(f"VTE allow_hyperlink={setting}: alternate-screen control failed")
        mode_outcomes.append({key: mode.get(key) for key in
                              ("main_before_present", "alternate_present",
                               "main_restored_present", "alternate_absent_after_restore")})
        appearance = row.get("appearance", {})
        if appearance.get("pixel_counts", {}).get("foreground_rgb_fabe46", 0) <= 0:
            problems.append(f"VTE allow_hyperlink={setting}: raster positive control failed")
        if row.get("cleanup", {}).get("status") != "completed":
            problems.append(f"VTE allow_hyperlink={setting}: widget cleanup failed")
        if row.get("surface_file_valid") is not True:
            problems.append(f"VTE allow_hyperlink={setting}: screenshot evidence absent or mismatched")
        if evidence_path is not None and verify_files and appearance.get("image"):
            image = Path(evidence_path).resolve().parent / "surfaces" / appearance["image"]
            require(image.is_file() and hashlib.sha256(image.read_bytes()).hexdigest() ==
                    appearance.get("sha256"), f"VTE screenshot digest mismatch for setting {setting}")
        if evidence_path is not None and verify_files:
            for name in ("main_before", "alternate", "restored"):
                shot = mode.get(name, {})
                image = Path(evidence_path).resolve().parent / "surfaces" / shot.get("image", "")
                require(image.is_file() and hashlib.sha256(image.read_bytes()).hexdigest() ==
                        shot.get("sha256"),
                        f"VTE {name} screenshot digest mismatch for setting {setting}")
    if mode_outcomes[0] != mode_outcomes[1]:
        problems.append("VTE alternate-screen outcomes differ across the hyperlink-only policy change")
    return {"link_targets_by_setting": link_outcomes,
            "link_query_status_by_setting": [row.get("link_query", {}).get("status")
                                              for row in rows],
            "mode_outcomes_by_setting": mode_outcomes, "problems": problems}


def check_record(record, evidence_path=None, verify_files=True):
    require(record.get("evidence") == "E23" and record.get("question") == QUESTION and
            record.get("method") == METHOD and record.get("schema") == EVIDENCE_SCHEMA,
            "wrong evidence identity")
    require(isinstance(record.get("utc"), str) and record["utc"].endswith("+00:00"),
            "missing UTC timestamp")
    require(isinstance(record.get("source_versions"), dict), "missing source versions")
    digests = record.get("collector_digests")
    require(isinstance(digests, dict) and "run.sh" in digests and "probe.py" in digests,
            "missing collector digests")
    require(all(re.fullmatch(r"[0-9a-f]{64}", value or "") for value in digests.values()),
            "invalid collector digest")
    require(record.get("recorder_sha256") == digests.get("run.sh"),
            "recorder digest does not match run.sh collector digest")
    if verify_files:
        for name, expected in digests.items():
            collector = Path(__file__).resolve().parent / name
            require(collector.is_file() and hashlib.sha256(collector.read_bytes()).hexdigest() == expected,
                    f"collector digest mismatch for {name}")
    if evidence_path is not None and verify_files:
        root = Path(evidence_path).resolve().parent
        for run in record.get("runs", []):
            host = run.get("host_actions", {})
            shot = host.get("screenshot", {})
            if shot.get("status") == "captured":
                image = root / "surfaces" / shot.get("image", "")
                require(image.is_file() and hashlib.sha256(image.read_bytes()).hexdigest() ==
                        shot.get("sha256"), f"screenshot digest mismatch in {run.get('case')}")
    runs = record.get("runs")
    require(isinstance(runs, list) and runs, "no actual app runs recorded")
    summaries = []
    for run in runs:
        case = run.get("case", "")
        app = run.get("application", "")
        require(run.get("layer") in ("direct", "tmux"), f"unknown path in {case}")
        summary = check_probe(run.get("probe", {}), app, case)
        require(run["probe"].get("collector_sha256") == digests.get("probe.py"),
                f"child probe digest mismatch in {case}")
        host = run.get("host_actions", {})
        if host.get("title_matched") is not True:
            summary["problems"].append(f"{case}: actual terminal window control failed")
        if host.get("ordinary_input", {}).get("status") != "injected":
            summary["problems"].append(f"{case}: synthetic host input was not injected")
        if summary["ordinary_input_status"] != "observed":
            summary["problems"].append(f"{case}: child did not receive the synthetic key")
        if host.get("resize", {}).get("status") != "observed":
            summary["problems"].append(f"{case}: target window resize was not observed")
        if run.get("application_exit_status") != 0:
            summary["problems"].append(f"{case}: terminal process did not exit cleanly")
        if run.get("layer") == "tmux" and run.get("tmux_cleanup") != "server-exited":
            summary["problems"].append(f"{case}: private tmux server cleanup failed")
        screenshot = host.get("screenshot", {})
        pixels = screenshot.get("dimensions", {}).get("pixel_counts", {})
        if screenshot.get("status") != "captured" or pixels.get("foreground_rgb_fabe46", 0) <= 0:
            summary["problems"].append(f"{case}: raster positive control failed")
        if run.get("surface_file_valid") is not True:
            summary["problems"].append(f"{case}: screenshot evidence is absent or mismatched")
        summaries.append({"case": case, **summary})
    vte = record.get("vte_policy", {})
    if vte:
        try:
            vte_summary = check_vte_policy(vte, evidence_path, verify_files)
            summaries.append({"case": "vte-policy", **vte_summary})
        except ValueError as error:
            summaries.append({"case": "vte-policy", "problems": [str(error)]})
    else:
        summaries.append({"case": "vte-policy", "problems": ["VTE policy contrast absent"]})
    for missing in record.get("not_attempted", []):
        summaries.append({"case": missing.get("application", "unknown"),
                          "not_attempted": missing.get("reason")})
    console = record.get("virtual_console", {})
    if console.get("status") != "not_attempted":
        summaries.append({"case": "virtual-console", "problems": ["unexpected console use in hosted run"]})
    return summaries


def retained_replay_problems(record, summaries):
    version = record.get("source_versions", {}).get("distro", {}).get("version_id")
    expected = RETAINED_EXPECTED.get(version)
    if expected is None:
        return [f"no retained evidence contract for distro release {version!r}"]
    by_case = {item.get("case"): item for item in summaries}
    problems = []
    for case in sorted(expected):
        item = by_case.get(case)
        if item is None:
            problems.append(f"published positive case is missing: {case}")
        elif item.get("not_attempted") or item.get("problems"):
            problems.append(f"published positive case lost its controls: {case}")
    return problems


def console_summary(record):
    """Interpret E23b independently of the guest and the graphical controls."""
    require((record["question"], record["method"], record["evidence"]) ==
            (QUESTION, "M13.2b", "E23b"), "wrong kernel console record")
    guest = record["guest"]
    require(guest["active"] == 1 and guest["kd_mode"] == 0 and record["qemu_exit"] == 0,
            "inactive console, wrong mode or guest failure")
    require(record["package"].startswith("linux-image-" + guest["kernel"] + "_") and record["qemu"],
            "missing kernel or emulator version")
    for name in ("console.c", "console.sh"):
        require(hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() ==
                record["sha256"][name], f"guest source mismatch for {name}")
    settings = valid_hex(guest["termios_before"], "termios")
    require(len(settings) == 60 and settings.hex() == guest["termios_after"],
            "guest termios not restored")
    require(valid_hex(guest["pattern_hex"], "pattern") ==
            b"\x1b[2J\x1b[H\x1b[31mX\x1b[0mY\x1b[3;7H", "wrong markers")
    before = valid_hex(guest["before_hex"], "initial cells")
    after = valid_hex(guest["after_hex"], "final cells")
    require(len(before) == len(after) == 8 and list(before[:2]) == guest["grid"] and
            before[2:4] == bytes((6, 2)) and before[4::2] == b"XY", "vcsa1 control failed")
    replies = {}
    for (name, request), observation in zip(EXPECTED_QUERIES.items(), guest["queries"], strict=True):
        require(observation["stimulus_hex"] == request and observation["elapsed_ns"] >= 250_000_000,
                f"{name} request or window changed")
        replies[name] = valid_hex(observation["response_hex"], name)
    # [LAW:verifiable-goals] The two independent positions use different origins and axis orders.
    position = f"\x1b[{before[3]+1};{before[2]+1}R".encode()
    require(replies["cursor_position"] == position and not replies["unknown_private"],
            "guest position or private control failed")
    return (f"tty1 {guest['kernel']} · {guest['grid']} rows/columns · "
            f"attributes {before[5]}, {before[7]} · sampled header and cells changed {before != after}"
            f" · {replies!r}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--retained", action="store_true",
                        help="replay a published E23 record, allowing explicitly classified invalid pilot cases")
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.evidence.read_bytes())
        if record["method"] == "M13.2b":
            print(console_summary(record))
            return 0
        summaries = check_record(record, args.evidence)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"evidence invalid: {error}")
        return 2
    for item in summaries:
        if item.get("not_attempted"):
            status = "not attempted"
        else:
            status = "usable" if not item.get("problems") else "control-failed"
        print(f"{item['case']}: {status}")
        for problem in item.get("problems", []):
            print(f"  {problem}")
        if item.get("positive_query_control"):
            print(f"  cursor-position positive control: intact; unknown private query: "
                  f"{item.get('unknown_private_status')}")
        if "link_targets_by_setting" in item:
            print(f"  OSC 8 target by allow_hyperlink false/true: {item['link_targets_by_setting']}")
    if args.retained:
        problems = retained_replay_problems(record, summaries)
        for problem in problems:
            print(f"retained evidence failed: {problem}")
        return 1 if problems else 0
    if any(item.get("problems") for item in summaries):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
