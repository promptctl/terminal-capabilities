"""Challenge the M20.1 reader with artificial recipients before launching npm."""
import json
import unittest

from read_npm import ENV, LINK, MISSING, PACKAGE, PROJECT, VERSION, summary, trials


def sink(kind, text):
    return dict(kind=kind, grid=[80, 24] if kind == "pty" else None, utf8=text,
                end_ns=1, eof=True, bytes=len(text.encode()), replacements=0,
                reads=[[0, len(text.encode())]] if text else [])


def fixture():
    cases = {}
    for name, request in trials():
        route = request["route"]
        data = dict(PROJECT)
        status, stderr = 0, ""
        if "writer" in request:
            writer = request["writer"]
            message = request["message"]
            data = dict(writer=writer, message=message, enabled=True, level="NaN", tty=[False, True])
            stderr = message if writer == "direct" else "npm error " + message.replace("\x1b", "^[")
        elif "dependencies" in request["manifest"]:
            status = 1
            data.update(error={"code": "ELSPROBLEMS"}, problems=[MISSING],
                        dependencies={PACKAGE: {"missing": True, "required": VERSION}})
            stderr = f"npm error code ELSPROBLEMS\nnpm error {MISSING}\n"
        stdout = (json.dumps(data) if "--json" in request["argv"]
                  else f"UNMET DEPENDENCY {PACKAGE}@{VERSION}")
        if route == "merged":
            sinks = {"merged": sink("pipe", stderr + stdout)}
        else:
            sinks = {"stdout": sink("pty" if route == "ptys" else "pipe", stdout),
                     "stderr": sink("pipe" if route == "pipes" else "pty", stderr)}
        cases[name] = dict(request=request, exit=status, sinks=sinks, elapsed_ns=2, removed=True, prefix_bytes=32)
    return dict(question="Q20.1", method="M20.1", versions={"npm": "test"}, node="test",
                cases=cases, env=ENV, stdin="devnull", cwd="<fixture>/project",
                user_and_global_npmrc="empty")


class Recipients(unittest.TestCase):
    def test_same_bits_different_reader(self):
        rows = "\n".join(summary(fixture()))
        self.assertIn("pipes/missing · exit 1 · JSON missing", rows)
        self.assertIn("merged/missing · exit 1 · invalid JSON · diagnosis present · report contiguous · SGR merged 0", rows)
        self.assertIn("display/auto · caret escapes, no OSC 8", rows)
        self.assertIn("Chalk NaN", rows)

    def test_diagnostic_inside_report_remains_a_recipient_failure(self):
        record = fixture()
        pipes = record["cases"]["pipes/missing"]["sinks"]
        payload = pipes["stdout"]["utf8"].replace("{", "{\n", 1)
        pipes["stdout"] = sink("pipe", payload)
        mixed = payload[:2] + pipes["stderr"]["utf8"] + payload[2:]
        record["cases"]["merged/missing"]["sinks"]["merged"] = sink("pipe", mixed)
        self.assertIn("invalid JSON · diagnosis present · report interleaved", "\n".join(summary(record)))

    def test_escaped_field_and_diagnostic_are_independent(self):
        record = fixture()
        sinks = record["cases"]["split/auto"]["sinks"]
        data = json.loads(sinks["stdout"]["utf8"])
        data["note"] = ["\x1b[1m"]
        sinks["stdout"] = sink("pipe", json.dumps(data))
        sinks["stderr"] = sink("pty", "npm error code ELSPROBLEMS\n")
        self.assertIn("decoded ESC 1 · diagnosis absent · SGR stdout 0", "\n".join(summary(record)))

    def test_url_alone_does_not_prove_link_or_scope(self):
        for message in (LINK[:-5], LINK.replace(".org", ".net"), LINK + "extra",
                        LINK.replace(".org", ".\x1b[31morg")):
            record = fixture()
            record["cases"]["display/auto"]["sinks"]["stderr"] = sink("pty", "npm error " + message)
            self.assertIn("display/auto · changed payload", "\n".join(summary(record)))

    def test_do_not_repair_an_osc_uri_in_the_positive_control(self):
        record = fixture()
        record["cases"]["direct"]["sinks"]["stderr"] = sink("pty", LINK.replace(".org", ".\x1b[31morg"))
        with self.assertRaisesRegex(ValueError, "Direct link"):
            summary(record)

    def test_invalid_report_survives_as_an_outcome_only_after_good_controls(self):
        record = fixture()
        sinks = record["cases"]["split/auto"]["sinks"]
        sinks["stdout"] = sink("pipe", "\x1b[0m" + sinks["stdout"]["utf8"])
        self.assertIn("invalid JSON · diagnosis present · SGR stdout 1", "\n".join(summary(record)))
        merged = record["cases"]["merged/clean"]["sinks"]
        merged["merged"] = sink("pipe", "extra" + merged["merged"]["utf8"])
        with self.assertRaisesRegex(ValueError, "JSON control"):
            summary(record)

    def test_wrong_route_short_read_unrelated_failure_or_broken_control(self):
        for case, stream, mutation in (
            ("direct", "stderr", sink("pty", "plain text")),
            ("fallback", "stderr", sink("pty", "npm error help")),
            ("split/auto", "stderr", sink("pipe", "npm error code ELSPROBLEMS")),
            ("pipes/clean", "stdout", {"eof": False}),
            ("pipes/missing", "stderr", sink("pipe", "npm error code EUSAGE")),
            ("merged/missing", "merged", sink("pipe", "npm error code ELSPROBLEMS")),
            ("merged/clean", "merged", {"bytes": 0}),
        ):
            record = fixture()
            record["cases"][case]["sinks"][stream].update(mutation)
            with self.subTest(case=case), self.assertRaises(ValueError):
                summary(record)


if __name__ == "__main__":
    unittest.main()
