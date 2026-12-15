"""Replay M13.6 and its historical controls without launching a terminal."""
import json
from pathlib import Path
import runpy
import sys

MAC = Path(__file__).resolve().parents[2] / "foundations/macos"
ORIGINAL = json.loads((MAC / "E22.json").read_bytes())
PILOT = json.loads((MAC / "failed/not-frontmost.json").read_bytes())["hosts"]["warp"]
compare = runpy.run_path(str(MAC / "read.py"))["compare"]


def marker(sample):
    """Require an initially absent, solid ten-cell bar within the same window."""
    # [LAW:verifiable-goals] A mask clipping the marker can leave a solid but short rectangle.
    if not sample or not sample["after_bounds"] or sample["before_green"] or sample["before_bounds"]:
        return None
    left, top, right, bottom = sample["after_bounds"]
    width, height = right - left, bottom - top
    x, y = sample["after"]
    if (sample["before"] == sample["after"] and 0 < left < right < x and 0 < top < bottom < y
            and 4 < width / 10 < 80 and width / 10 < height < 4 * width / 10
            and sample["after_green"] == width * height):
        return [width, height]
    return None


def requests(route):
    return {key: row["request"] for key, row in route["queries"].items()}


def read(record):
    # [LAW:parse-dont-validate] The launch marker attests to actual entry on the US keyboard.
    # An attempted command alone cannot identify the child or a responding terminal.
    if (record["question"], record["method"]) != ("Q13.1", "M13.6"):
        raise ValueError("wrong registration")
    trial = record["trial"]
    if (record["warp"]["Identifier"] != "dev.warp.Warp-Stable" or
            trial["launch"] != dict(warp_ancestor=True, foreground=True, paired_pty=True)
            or not trial["warp_frontmost"] or not trial["no_server"]):
        raise ValueError("unverified launch, ownership or server cleanup")
    if (trial["screen"], trial["requests"]) not in (
            ("block", []), ("alternate", ["1b5b3f3130343968", "1b5b3f313034396c"])):
        raise ValueError("screen entry or restoration")
    reference = requests(ORIGINAL["hosts"]["terminal"]["direct"])
    if (record["stimulus"] != ORIGINAL["stimulus"] or record["child_sha256"] != ORIGINAL["child_sha256"]
            or any(requests(trial[route]) != reference for route in ("direct", "tmux"))):
        raise ValueError("different patch, child or questions")

    # [LAW:one-source-of-truth] Apply the same cursor, read-window and client
    # checks to all five pairs. The pixel observation has its own control.
    replies = compare({"hosts": {**ORIGINAL["hosts"], "warp": trial}})
    pairs = {name: {k: r[k] for k in ("matched_grid", "client_link", "direct", "pane")}
             for name, r in replies.items()}
    return dict(matches_failed_binary=record["warp"]["sha256"] == PILOT["binary_sha256"],
                pairs=pairs, marker_px={r: marker(trial.get(r + "_surface")) for r in ("direct", "tmux")},
                first_lflag_delta={r: trial[r]["transition_lflag_delta"] for r in ("direct", "tmux")})


if __name__ == "__main__":
    print(json.dumps(read(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
