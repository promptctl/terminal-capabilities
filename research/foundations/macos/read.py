"""Reconstruct replies, client framing, application callbacks and pixel controls independently."""
import json
import re
import sys
from pathlib import Path

URL = "https://example.org/study"


def check(test, message):
    if not test:
        raise ValueError(message)


def answers(route):
    check(route["foreground"] and route["restored"] and "failure" not in route, "ownership or cleanup")
    values = {}
    for name, probe in route["queries"].items():
        check(160_000_000 <= probe["end_ns"] and all(
            0 <= t <= probe["end_ns"] for t, _ in probe["reads"]), "incomplete window")
        values[name] = b"".join(bytes.fromhex(data) for _, data in probe["reads"]).decode("ascii")
    check(values["position"] == "\x1b[3;7R" and values["ascii"] == "\x1b[1;2R"
          and values["clear_row"] == "\x1b[8;1R", "failed cursor controls")
    return values


def effects(surface, dimensions):
    check("failure" not in surface and surface["dimensions"] == dimensions, "uncalibrated surface")
    w, h = surface["cell"]
    check(abs(w * 80 - dimensions[0]) <= 10 and h > w, "marker geometry")
    straight, first, curled, last = surface["underline"]
    check(all(len(scan) == h for scan in (straight, first, curled, last)), "truncated patch")
    check([name for name, _ in surface["clicks"]] ==
          ["neighbour", "label", "right", "escaped", "fallback", "again"], "unmatched click order")
    targets = {}
    for name, events in surface["clicks"]:
        check(events and events[0] == "click" and events.count("click") == 1, "missing callback")
        targets[name] = events[1:]
    return dict(targets=targets, red_pixels=list(map(sum, surface["underline"])),
                red_rows=[sum(n > 0 for n in patch) for patch in surface["underline"]],
                blank_rgb_range=surface["blank_rgb_range"])


def compare(record):
    result = {}
    for name, host in record["hosts"].items():
        check("failure" not in host and host["direct"]["client_exit"] == 0, "client did not complete")
        paired_size = host["tmux"]["size"] == host["direct"]["size"]
        frame = bytes.fromhex(host["direct"]["client_frame"])
        check(b"there" in frame and frame.endswith(b"END") and b"there " + URL.encode() in frame,
              "incomplete client frame")
        result[name] = dict(matched_grid=paired_size,
                            direct=answers(host["direct"]), pane=answers(host["tmux"]),
                            client_link=bool(re.search(rb"\x1b]8;[^;]*;" + re.escape(URL.encode())
                                                      + rb"\x1b\\there\x1b]8;;\x1b\\", frame)))
    host = record["hosts"]["wezterm"]
    check(host["host_exit"] == 0 and result["wezterm"]["matched_grid"], "GUI cleanup or grid")
    expected = b"".join(f"\x1b[<0;{x};{y}{kind}".encode()
                        for x, y in [(1, 2), (4, 2), (7, 2), (4, 3), (9, 4), (1, 2)]
                        for kind in "Mm")
    check(bytes.fromhex(host["direct"]["calibration"]) == expected, "wrong click coordinates")
    surface = host["surface"]
    dimensions = surface["calibrate"]["dimensions"]
    for name in ("direct", "tmux"):
        result["wezterm"][name + "_surface"] = effects(surface[name], dimensions)
    check(result["wezterm"]["direct_surface"]["targets"]["label"] == [URL], "direct positive")
    return result


if __name__ == "__main__":
    print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
