"""Compare actual installed sink commitments to the independent native trial."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from image_animation_read import CONTROL, ROOT, command, load, native, require, verify

CALLER = ROOT / "evidence/E166d.json"


def installed(record):
    require(record["method"] == "M10.8b" and record["package"] == "0.56.0" and
            record["exit"] == 0 and not record["diagnostics"],"archive trial")
    verify(CONTROL,record["controls"]["evidence/E166.json"])
    verify(ROOT/"implementation/image_animation_trial.mjs",record["caller"])
    verify(ROOT/"implementation/image_animation_trial.py",record["recorder"])
    verify(ROOT/"implementation/session_trial.py",record["tools"]["session_trial.py"])
    control = load(CONTROL)
    native(control)
    data = control["runs"]["direct"]["child"]
    loop,anchor = data["loop"],data["placeholder"]
    base = [command(loop["base"]).hex()]
    cases = {row["name"]:row for row in record["cases"]}
    effects = {"playback":("animate",base+[command(loop[name]).hex() for name in ("added","running","composition_before")]),
               "composition":("advanced",base+[command(loop[name]).hex() for name in ("added","pinned_second","composed")]),
               "placeholder":("advanced",[command(anchor[name]).hex() for name in ("virtual_only","anchored")])}
    static = {"static-only":"support.missing","lost-frame":"support.missing","composition-filtered":"path.blocked",
              "frame-grant-absent":"image.grant-required","placeholder-grant-absent":"image.grant-required",
              "no-motion":"image.no-advanced-request"}
    refused = {"machine":"sink.machine","replacement":"image.placement-stale","copy":"image.placement-stale"}
    require(set(cases) == set(effects) | set(static) | set(refused) | {"unknown"} and len(cases)==len(record["cases"]),
            "decision matrix")
    for name,(action,writes) in effects.items():
        row = cases[name]
        require(row["action"]==action and row["received"]==writes and not row["readyBefore"] and row["readyAfter"]
                and row["accepted"],"owned advanced command "+name)
    for name,cause in static.items():
        row = cases[name]
        require(row["action"]=="static" and row["reason"]==cause and row["received"]==base and row["accepted"],
                "ordinary-only fallback "+name)
    require(cases["unknown"]["action"]=="text" and
            cases["unknown"]["received"]==[b"[preview unavailable]".hex()] and not cases["unknown"]["accepted"],
            "plain text fallback")
    for name,cause in refused.items():
        row = cases[name]
        require(row["action"]=="skip" and row["reason"]==cause and not row["received"] and not row["accepted"] and
                not row["readyAfter"],"no commitment "+name)
    require(not any(row["readyAfterClose"] for row in cases.values()),"expired viewer")
    return len(cases)


if __name__ == "__main__":
    print(f"{installed(load(CALLER))} installed animation and fallback cases")
