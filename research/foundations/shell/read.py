"""Compare emitted and relayed marks with selections and status at each consumer."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from observe import children, require

MODES = ("none", "explicit", "host", "both")
EMBEDDED = "explicit-embedded-pane"


def label(selection):
    for word in ("ALPHA", "BETA"):
        if selection["markers"] == [word + str(i) for i in range(1, 33)]:
            return word
    return f"{len(selection['markers'])} markers"


def compare(direct, pane, extra):
    if "failure" in direct:
        require(direct["failure"] == "RuntimeError" and set(direct["runs"]) == {*MODES, "none-pane"}
                and direct["runs"]["none-pane"]["child"]["failure"] == "CalledProcessError",
                "unrecognised failed host")
        direct = {k: v for k, v in direct.items() if k != "failure"}
        direct["runs"] = {k: direct["runs"][k] for k in MODES}
    for key in ("profile", "binary_sha256", "tmux", "system", "harness_sha256"):
        require(direct[key] == pane[key] == extra[key], "host changed")
    result = {}
    fixtures = {}
    for run, cases in ((direct, MODES), (pane, [m + "-pane" for m in MODES]), (extra, [EMBEDDED])):
        for name, row in children(run, cases):
            stages = row["stages"]
            require(row["exit"] == 0 and [s["command"] for s in stages] == ["", "good", "bad"],
                    "commands or exit")
            for i, stage in enumerate(stages):
                screen = stage["screen"]
                require(stage["status"] == [0, 0, 7][:i+1] and screen["prompt"] == 1
                        and not screen["other"], "wrong command or prompt")
                if i:
                    require(screen["markers"][-1:] == [("ALPHA" if i == 1 else "BETA") + "32"],
                            "missing output")
            last = stages[-1]
            nav = row["navigation"]
            require(len(nav) == 3, "missing navigation")
            if name.endswith("-pane"):
                require(row["session_absent"], "pane cleanup")
                jumps = [n["line"] for n in nav]
                fixtures[name] = (row["description"], row["zsh"], row["module"], last["shell"],
                                  [s["screen"] for s in stages])
            else:
                require(last["host"] == last["shell"], "direct path")
                jumps = [label(n["selected"]) for n in nav]
            result[name] = dict(shell=last["shell"], host=last["host"],
                                status=last["consumer"]["last_cmd_exit_status"],
                                pane_status=last.get("pane_status"), output=label(last["selected"]), jumps=jumps)
    require(fixtures[EMBEDDED] == fixtures["explicit-pane"], "unmatched prompt placement")
    require(result["host"]["jumps"][:2] == ["BETA", "ALPHA"] and
            result["host-pane"]["jumps"][:2] == ["STUDY> bad", "STUDY> good"], "positive navigation")
    return result


if __name__ == "__main__":
    for path, r in compare(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])).items():
        print(path, json.dumps(r))
