"""Check the ZLE observations against the actual E16 successor and terminal history."""
import hashlib
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

if __package__:
    from . import read_fzf
else:
    import read_fzf

require = read_fzf.require
ENABLE = b"\x1b[?2004h"


def framing(raw, text):
    if raw == text.encode():
        return "plain"
    require(raw == read_fzf.paste(text, True).encode(), "Wrong paste payload")
    return "bracketed"


def editor(case, history):
    require(case["foreground"] is True and case["exit"] == case["owner_exit"] == 0
            and case["restored"] is True, "Editor or cleanup failed")
    events = case["events"]
    kinds = [e[1] for e in events]
    require(kinds[:4] == ["prior", "editor", "sent", "input"] and kinds[-1] == "after"
            and kinds[4:-1] and set(kinds[4:-1]) == {"output"}, "Missing editor events")
    require(all(0 <= a[0] <= b[0] for a, b in zip(events, events[1:])), "Reordered editor events")
    prior, startup, sent, keys, *output, after = [bytes.fromhex(e[2]) for e in events]
    generated = "".join(reply for e in history if e["kind"] == "output" for reply in e["replies"])
    require("".join(case["prior_replies"]) == generated, "Different replies in replay")
    original = next(e["hex"] for e in history if e["kind"] == "read")
    require(prior.hex() == original, "Prior paste differs from selector successor")
    require("edit>" in case["prompt_rows"] and b"edit> " in startup and startup.count(ENABLE) == 1,
            "Missing editor prompt or enable")
    require(sent == (startup.replace(ENABLE, b"") if case["suppress"] else startup),
            "Unverified editor intervention")
    require(keys.endswith(b"\r"), "Missing accept key")
    result = bytes.fromhex(case["value"])
    command = "withheld" if case["suppress"] else "forwarded"
    during = framing(keys[:-1], "A\x01B")
    resets = b"".join(output).count(b"\x1b[?2004l")
    return (f"{case['mode']} {case['action']} · prior {framing(prior, 'next')} · enable {command}"
            f" · sent {during} · accepted {result!r} · resets {resets} · after {framing(after, 'next')}"
            f" · lflag XOR {case['lflag_delta']:#x}")


def summary(record, source):
    require("failure" not in record and record["question"] == "Q25.1" and record["method"] == "M25.1"
            and record["browser_exit"] == 0 and record["headless"] is True, "Invalid ZLE study")
    require(record["source_sha256"] == hashlib.sha256(source).hexdigest(), "Wrong selector record")
    control = json.loads(source)
    read_fzf.summary(control)
    require(all(control[key] == record[key] for key in ("engine", "helper_sha256", "lock_sha256", "chrome")),
            "Terminal engine changed")
    histories = {(c["mode"], c["action"]): c["events"] for c in control["cases"]
                 if c["mode"] != "reset" and c["action"] != "omit"}
    expected = {(mode, action, suppress) for mode, action in histories for suppress in (False, True)}
    lines = [record["zsh"] + " · replayed fzf output into xterm.js " + record["engine"]]
    for case in record["cases"]:
        key = case["mode"], case["action"], case["suppress"]
        require(type(key[-1]) is bool and key in expected, "Unexpected editor comparison")
        expected.remove(key)
        lines.append(editor(case, histories[key[:2]]))
    require(not expected, "Missing editor comparison")
    return lines


if __name__ == "__main__":
    print(*summary(json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2]).read_bytes()), sep="\n")
