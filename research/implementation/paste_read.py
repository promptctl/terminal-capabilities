"""Interpret M14.2 without running the renderer, terminal or library."""
import json
from pathlib import Path
import sys

BRACKET = "\x1b[200~{}\x1b[201~"
CONDITIONS = {(mode, case) for mode in (True, False)
              for case in ("accept", "cancel", "interrupt", "write")} | {(False, "restore"), (False, "write-restore")}


def require(valid, message):
    if not valid:
        raise ValueError(message)


def read(record):
    require((record["question"], record["method"]) == ("Q14.1", "M14.2"), "registration")
    require(record["browser_exit"] == 0 and bytes.fromhex(record["input_pipe"]) == b"alpha\nbravo\n", "fixture")
    remaining = CONDITIONS.copy()
    results = []
    for row in record["trials"]:
        initial, case = row["initial"], row["case"]
        require((initial, case) in remaining, "unknown or duplicate trial")
        remaining.remove((initial, case))
        app = row["consumer"]
        require(row["foreground"] and app["terminal"] and app["pipes"] == [True, True], "wrong channels")
        require(row["restored"] and row["elapsed_ns"] > 0, "fixture cleanup or timing")
        require(all(row[k]["grid"] == [80, 24] for k in ["before", "answer", "next"]), "grid")
        require(row["before"]["enabled"] is initial and row["before"]["data"] == "", "initial mode")
        require(bytes.fromhex(row["query"]) == b"\x1b[?2004$p", "mode request")
        reply = "\x1b[?2004;1$y" if initial else "\x1b[?2004;2$y"
        require(row["answer"]["data"] == reply and bytes.fromhex(app["received"]) == reply.encode(), "reply path")
        require(app["prior"] == ("set" if initial else "reset"), "prior mode")
        if "write" not in case:
            require(bytes.fromhex(row["shown"]) == (b"" if initial else b"\x1b[?2004h") + b"PICK", "screen marker")
            require(row["during"]["enabled"] and row["during"]["grid"] == [80, 24] and
                    row["during"]["data"] == BRACKET.format("brav"), "picker paste")
            if case != "interrupt":
                stimulus = BRACKET.format("brav") + ("\x1b" if case == "cancel" else "\r")
                require(bytes.fromhex(app["action"]) == stimulus.encode(), "selection delivery")
        expected = {"write": "EBADF", "write-restore": "EBADF", "interrupt": "SIGINT", "cancel": "cancel"}
        require(app["result"] == expected.get(case, "accept"), "wrong intervention")
        require(("restore" in case) == (app.get("restoreError") == "EBADF"), "restore intervention")
        require(row["unchanged"] is False or row["local_flags"][1] == row["local_flags"][2], "terminal flag record")
        # [LAW:verifiable-goals] Keep wire, accepted bytes, mode and observed next paste independent.
        result = bytes.fromhex(row["result_pipe"])
        next_paste = row["next"]["data"]
        expected_paste = BRACKET.format("A\x01B") if initial else "A\x01B"
        results.append(dict(case=case, initial=initial, result=result.hex(), flags_same=row["unchanged"],
                            output_matches=result == (b"bravo\n" if app["result"] == "accept" else b""),
                            tail=bytes.fromhex(row["tail"]).hex(), next_paste=next_paste.encode().hex(),
                            mode_same=row["next"]["enabled"] is initial, paste_same=next_paste == expected_paste,
                            result_status=app["result"], restoration_error=app.get("restoreError")))
    require(not remaining, "missing condition")
    return results


if __name__ == "__main__":
    for observation in read(json.loads(Path(sys.argv[1]).read_bytes())):
        print(json.dumps(observation, sort_keys=True))
