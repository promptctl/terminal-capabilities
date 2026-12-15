"""Interpret M17.3 bytes, mode reports, page events and pane delivery independently."""
import json
import re
from pathlib import Path
import sys

MODES = (1000, 1002, 1003, 1006, 1016)
MODE_TEXT = {0: "unrecognised", 1: "set", 2: "reset", 3: "permanent-set", 4: "permanent-reset"}
EXPECTED_CASES = {
    "reset-control": [],
    "legacy-1000": [1000], "sgr-1000": [1000, 1006],
    "sgr-1002": [1002, 1006], "sgr-1003": [1003, 1006],
    "pixel-1016": [1000, 1006, 1016], "tmux-reserved": [1002, 1006]
}
SGR = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
MODE_REPLY = re.compile(rb"\x1b\[\?(\d+);([0-4])\$y")
LEGACY = re.compile(rb"\x1b\[M(...)", re.DOTALL)


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def mouse_events(data):
    found = []
    spans = []
    for match in SGR.finditer(data):
        code, x, y = map(int, match.group(1, 2, 3))
        spans.append(match.span())
        found.append({"format": "sgr", "code": code, "x": x, "y": y, "final": match.group(4).decode(),
                      "modifiers": [name for bit, name in ((4, "shift"), (8, "alt"), (16, "control")) if code & bit],
                      "wheel": bool(code & 64), "motion": bool(code & 32)})
    for match in LEGACY.finditer(data):
        if any(start < match.end() and match.start() < end for start, end in spans):
            continue
        code, x, y = (value - 32 for value in match.group(1))
        found.append({"format": "legacy", "code": code, "x": x, "y": y, "final": "M",
                      "modifiers": [name for bit, name in ((4, "shift"), (8, "alt"), (16, "control")) if code & bit],
                      "wheel": bool(code & 64), "motion": bool(code & 32)})
    return found


def state_rows(rows, source):
    result = {}
    for row in rows:
        mode, status = row.get("mode"), row.get("status")
        require(mode in MODES, source + " query has an unknown mode")
        require(status is None or status in MODE_TEXT, source + " query has an invalid status")
        reply = bytes.fromhex(row["reply_hex"])
        parsed = [(int(m.group(1)), int(m.group(2))) for m in MODE_REPLY.finditer(reply)]
        if status is None:
            require(not parsed, source + " called a replied query silent")
        else:
            require(parsed == [(mode, status)], source + " reply does not match its query")
        require(mode not in result, source + " repeated a mode query")
        result[mode] = status
    require(set(result) == set(MODES), source + " did not query every mode")
    return result


def segment_map(case):
    app = case["app"]
    return {row["index"]: bytes.fromhex(row["input_hex"]) for row in app["segments"]}


def interpret_case(case):
    case_id, route = case["id"], case["route"]
    expected_modes = EXPECTED_CASES[case_id]
    require(case["set"] == expected_modes, "wrong requested mode set")
    require(case["cleanup"]["page_disposed"] and case["cleanup"]["page_closed"], "page cleanup failed")
    require(case.get("hostExit", {}).get("signal") is None, "host was killed")
    app = case["app"]
    require(app["restored"] is True, "PTY settings were not restored")
    before = state_rows(app["queries_before"], "entry")
    after_set = state_rows(app["queries_after_set"], "set")
    after = state_rows(app["cleanup"], "cleanup")
    writes = app.get("mode_writes", [])
    for mode in MODES:
        mode_writes = [row for row in writes if row["mode"] == mode]
        expected_writes = (["enable", "restore"] if before[mode] == 2 and mode in expected_modes else [])
        require([row["action"] for row in mode_writes] == expected_writes, "mode writes lack a known reset state or pair")
        for row in mode_writes:
            suffix = "h" if row["action"] == "enable" else "l"
            require(row["complete"] and row["written"] == 4 + len(str(mode)) and
                    bytes.fromhex(row["hex"]) == f"\x1b[?{mode}{suffix}".encode(),
                    "mode write did not complete with the expected bytes")
        if before[mode] in (1, 3):
            require(after[mode] == before[mode], "initially enabled mode changed at cleanup")
        elif before[mode] == 2 and mode in expected_modes:
            if after_set[mode] in (1, 3):
                require(after[mode] == 2, "enabled mode was not restored")
            else:
                require(after[mode] == 2, "mode that stayed reset changed at cleanup")
        elif before[mode] is not None:
            require(after[mode] == before[mode], "untouched mode changed")

    segments = segment_map(case)
    stimulus_by_segment = {row["segment"]: row["id"] for row in case["stimuli"]}
    require(set(segments) == set(stimulus_by_segment), "missing or extra input segment")
    delivered = {name: data for number, data in segments.items() for name in [stimulus_by_segment[number]]}
    outer = {}
    for item in case["outer"]:
        if item["stimulus"] not in ("setup", "resize", "close"):
            outer[item["stimulus"]] = outer.get(item["stimulus"], b"") + bytes.fromhex(item["hex"])

    events = {name: mouse_events(data) for name, data in delivered.items()}
    outer_events = {name: mouse_events(data) for name, data in outer.items()}
    require(delivered.get("keyboard-control") == b"x", "ordinary keyboard control did not reach writer exactly once")
    require(delivered.get("press-release", b"") != b"x", "mouse bytes were confused with the key control")

    # A direct mode whose query was acknowledged but emitted no event is a failed positive control.
    selected_tracking = next((mode for mode in expected_modes if mode in (1000, 1002, 1003)), None)
    positive = events["press-release"]
    direct_positive = bool(positive)
    if selected_tracking is not None and route == "direct" and before[selected_tracking] is not None:
        require(after_set[selected_tracking] in (1, 3), "direct tracking mode did not become active")
        require(direct_positive, "direct click control emitted no event")

    seen_formats = {event["format"] for group in events.values() for event in group}
    encoding = next(iter(seen_formats)) if len(seen_formats) == 1 else "mixed" if seen_formats else "unknown"
    outer_formats = {event["format"] for group in outer_events.values() for event in group}
    outer_encoding = next(iter(outer_formats)) if len(outer_formats) == 1 else "mixed" if outer_formats else "unknown"

    units = "css-pixels" if after_set[1016] in (1, 3) else "cells"
    coordinate_check = None
    if direct_positive:
        event = next(event for event in events["press-release"] if event["format"] == encoding)
        sample = case["samples"]["press"]
        geometry = sample["geometry"]
        point = sample["position"]
        if units == "cells":
            coordinate_check = {"expected": [4, 4], "actual": [event["x"], event["y"]],
                                "matches": [event["x"], event["y"]] == [4, 4]}
        else:
            expected = [round(point["x"] - geometry["left"]), round(point["y"] - geometry["top"])]
            actual = [event["x"], event["y"]]
            coordinate_check = {"expected_css": expected, "actual": actual,
                                "matches": all(abs(a - b) <= 2 for a, b in zip(actual, expected)),
                                "unit": "css-pixels", "scale": geometry["scale"]}

    if case_id == "reset-control":
        require(all(not group for group in events.values()), "reset tracking control emitted mouse events")
    require(not events.get("stationary"), "stationary pointer movement emitted duplicate motion")
    require(not events.get("outside-cell"), "outside-cell control reached terminal widget")

    return {"id": case_id, "route": route, "mouse_option": case["mouse_option"],
            "entry": {str(mode): MODE_TEXT[status] if status is not None else "silent" for mode, status in before.items()},
            "after_set": {str(mode): MODE_TEXT[status] if status is not None else "silent" for mode, status in after_set.items()},
            "cleanup": {str(mode): MODE_TEXT[status] if status is not None else "silent" for mode, status in after.items()},
            "tracking_mode": selected_tracking, "encoding": encoding, "outer_encoding": outer_encoding,
            "encoding_transformed_by_pane": route == "pane" and outer_encoding != encoding,
            "units": units,
            "events": events, "outer_events": outer_events, "coordinate_check": coordinate_check,
            "keyboard_bytes": delivered["keyboard-control"].hex(),
            "mode_writes": writes,
            "pane_reserved_click": route == "pane" and case["mouse_option"] == "on" and
                not events.get("reserved-shift-click"),
            "grid_after_resize": case["resize"]["geometry"], "restored": app["restored"]}


def read(record, e22=None):
    require(record.get("question") == "Q17.1" and record.get("method") == "M17.3", "wrong study")
    require(record.get("cleanup", {}).get("browser_closed") is True, "browser cleanup failed")
    require(len(record["cases"]) == 13, "incomplete route and mode matrix")
    outcomes = [interpret_case(case) for case in record["cases"] if "failure" not in case]
    require(len(outcomes) == len(record["cases"]), "a collection setup failed")
    keys = {(row["id"], row["route"], row["mouse_option"]) for row in outcomes}
    expected = {(case, route, option) for case in EXPECTED_CASES if case != "tmux-reserved" for route, option in
                (("direct", "none"), ("pane", "off"))}
    expected.add(("tmux-reserved", "pane", "on"))
    require(keys == expected, "missing or repeated contrast")
    if e22 is not None:
        direct = e22["hosts"]["wezterm"]["direct"]
        require(e22["method"] == "M13.1c" and direct["restored"] is True, "E22 control invalid")
        require(bool(direct["mouse"]) and direct["calibration"].startswith("1b5b3c"), "E22 SGR control absent")
    return {"method": "M17.3", "cases": outcomes,
            "e22_reference": {"checked": e22 is not None, "method": e22.get("method") if e22 else None}}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("record", type=Path)
    parser.add_argument("--e22", type=Path, default=Path(__file__).resolve().parents[1] / "foundations/macos/E22.json")
    args = parser.parse_args()
    print(json.dumps(read(json.loads(args.record.read_bytes()), json.loads(args.e22.read_bytes())), indent=2))
