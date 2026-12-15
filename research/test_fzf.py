"""Challenge selection, reply attribution and the return to the next input owner."""
import hashlib
import json
import unittest
from pathlib import Path

from read_fzf import replay, summary

ROOT = Path(__file__).resolve().parent


def recorded():
    return json.loads((ROOT / "evidence/E16.json").read_bytes())


def example():
    # [LAW:behavior-not-structure] Split the outward request. A second reply
    # travels beside the withheld report and must still reach the PTY.
    report = "\x1b[?2004;1$y"
    cpr = "\x1b[1;1R"
    wrap = "\x1b[200~{}\x1b[201~".format
    events = [
        dict(kind="entry", write="\x1b[?2004h", text="next", encoded=wrap("next"), grid=[80, 24]),
        dict(kind="layout", pipes=[True, True], stderr_tty=True, foreground=True, grid=[80, 24],
             candidates="alpha\nbvolt\nbravo\n"),
        dict(kind="output", hex=b"\x1b[?20".hex(), rows=[], synchronized=False, replies=[]),
        dict(kind="output", hex=b"04$p\x1b[6n".hex(), rows=[], synchronized=False, replies=[report, cpr]),
        dict(kind="reply", sent=cpr),
    ]
    for prompt, choices, key in [
        (">", ["3/3", "> alpha", "bvolt", "bravo"], "b"),
        ("> b", ["2/3", "> bvolt", "bravo"], "ra"),
        ("> bra", ["1/3", "> bravo"], "v"),
        ("> brav", ["1/3", "> bravo"], "\r"),
    ]:
        grid = [prompt, *choices]
        rows = [dict(text=line, background=236 if line == choices[1] else None) for line in grid]
        events.append(dict(kind="output", hex="\n".join(grid).encode().hex(),
                           replies=[], rows=rows, synchronized=False))
        events.append(dict(kind="paste", text=key, encoded=wrap(key), sent=wrap(key))
                      if key == "ra" else dict(kind="key", text=key, sent=key))
    events.extend([
        dict(kind="exit", status=0, stdout="brav\nbravo\n"),
        dict(kind="output", hex=b"\x1b[?2004l".hex(), rows=[], synchronized=False, replies=[]),
        dict(kind="drained", before=[0] * 7, after=[0] * 7),
        dict(kind="ready", raw=True, foreground=True, flush=False),
        dict(kind="paste", text="next", encoded="next", sent="next"),
        dict(kind="read", elapsed_ns=150_000_000, hex=b"next".hex()),
        dict(kind="cleanup", restored=True, owner_exit=0),
    ])
    return dict(mode="withhold", action="accept",
                events=[dict(ns=i * 150_000_000, **e) for i, e in enumerate(events)])


class Selector(unittest.TestCase):
    def test_cursor_replies_preserved_in_every_field_case(self):
        for case in recorded()["cases"]:
            replies = "".join(e["sent"] for e in case["events"] if e["kind"] == "reply")
            self.assertEqual(replies.count("\x1b[1;1R"), 3)

    def test_correct_selection_changed_paste_and_stale_input_are_distinct(self):
        case = example()
        self.assertIn("next paste reset (changed), reader exact", replay(case))
        next(e for e in case["events"] if e["kind"] == "read")["hex"] = b"oldnext".hex()
        self.assertIn("reader different bytes", replay(case))

    def test_result_pipe_failure_with_intact_handoff(self):
        case = example()
        next(e for e in case["events"] if e["kind"] == "exit")["stdout"] = "brav\nalpha\n"
        result = replay(case)
        self.assertIn("unexpected result", result)
        self.assertIn("reader exact", result)

    def test_failure_of_controls_limits_the_result(self):
        for kind, patch in [
            ("entry", dict(encoded="next")), ("layout", dict(foreground=False)),
            ("layout", dict(pipes=[False, True])), ("reply", dict(sent="")),
            ("reply", dict(sent="\x1b[?2004;1$y\x1b[1;1R")), ("paste", dict(sent="ra")),
            ("exit", dict(ns=0)), ("ready", dict(flush=True)),
            ("read", dict(elapsed_ns=149_999_999)), ("cleanup", dict(restored=False)),
        ]:
            with self.subTest(kind=kind, patch=patch):
                case = example()
                next(e for e in case["events"] if e["kind"] == kind).update(patch)
                with self.assertRaises(ValueError):
                    replay(case)

    def test_no_intervention_without_request_and_report(self):
        for patch in [dict(hex="41"), dict(replies=["\x1b[1;1R"])]:
            case = example()
            next(e for e in case["events"] if e.get("replies")).update(patch)
            with self.assertRaisesRegex(ValueError, "Mode report"):
                replay(case)

    def test_stale_selection_and_unobserved_teardown(self):
        case = example()
        match = next(e for e in case["events"] if any(r["text"] == "> brav" for r in e.get("rows", [])))
        match["synchronized"] = True
        with self.assertRaisesRegex(ValueError, "completed frame"):
            replay(case)
        match["synchronized"] = False
        match["rows"][-1]["background"] = None
        with self.assertRaisesRegex(ValueError, "highlight"):
            replay(case)
        case = example()
        case["events"].pop()
        with self.assertRaisesRegex(ValueError, "cleanup"):
            replay(case)


class RetainedSelector(unittest.TestCase):
    def test_browser_instruments(self):
        record = recorded()
        for path, key in [("fzf.mjs", "helper_sha256"), ("package-lock.json", "lock_sha256")]:
            self.assertEqual(hashlib.sha256((ROOT / "display" / path).read_bytes()).hexdigest(),
                             record[key])

    def test_published_cases(self):
        lines = summary(recorded())[1:]
        self.assertEqual(len(lines), 7)
        self.assertTrue(all("reader exact" in line and "unexpected result" not in line for line in lines))
        self.assertEqual(sum("exit 130" in line for line in lines), 3)
        self.assertEqual(sum("parsed after exit observed" in line for line in lines), 6)
        self.assertEqual([line.split(" · ")[1] for line in lines
                          if "report withheld" in line and "next paste reset (changed)" in line],
                         ["accept", "cancel"])
        self.assertEqual(sum("as entered" in line for line in lines), 5)

    def test_default_or_unchanged_selection_does_not_prove_paste_mattered(self):
        record = recorded()
        control = next(c for c in record["cases"] if c["action"] == "omit")
        next(e for e in control["events"] if e["kind"] == "exit")["stdout"] = "bv\nbravo\n"
        with self.assertRaisesRegex(ValueError, "Omission"):
            summary(record)
        record["cases"].remove(control)
        with self.assertRaisesRegex(ValueError, "Missing"):
            summary(record)


if __name__ == "__main__":
    unittest.main()
