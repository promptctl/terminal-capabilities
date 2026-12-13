"""Challenge the distinction between pane input, a suppressed frame and silence."""
import json
import unittest
from pathlib import Path

from read_clients import classify, observe, summary

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT / "evidence/E04.json").read_bytes()


class Clients(unittest.TestCase):
    def test_sentinels_are_not_a_reply(self):
        self.assertEqual(classify(b"l\x1b[7;13Rr"), "intact")
        self.assertEqual(classify(b"l\x1b[1;1Rr"), "different bytes")
        self.assertEqual(classify(b"lr"), "sentinels only")
        self.assertEqual(classify(b""), "silent")

    def test_incomplete_window_is_not_silence(self):
        with self.assertRaisesRegex(ValueError, "Short pane"):
            observe(dict(elapsed_ns=149_999_999, hex=""))

    def test_excluded_pilot(self):
        with self.assertRaisesRegex(ValueError, "Excluded"):
            summary(json.loads((ROOT / "failed/P08b.json").read_bytes()), SOURCE)

    def test_missing_controls(self):
        for kind, patch in [
            ("membership", dict(same_pane=False)), ("membership", dict(pane_grid=[79, 24])),
            ("membership", dict(gate="on")), ("membership", dict(clients={})),
            ("output", dict(sent="")), ("inject", dict(client="C")), ("queue", dict(pending=0)),
            ("detach", dict(restored=False)), ("cleanup", dict(session_gone=False)),
        ]:
            with self.subTest(kind=kind, patch=patch):
                record = json.loads((ROOT / "evidence/E13.json").read_bytes())
                next(e for e in record["events"] if e["kind"] == kind).update(patch)
                with self.assertRaises(ValueError):
                    summary(record, SOURCE)

    def test_check_route_before_interpreting_a_missing_response(self):
        record = json.loads((ROOT / "evidence/E13.json").read_bytes())
        held = next(e for e in record["events"] if e.get("label") == "held")
        held["hex"] = b"lr".hex()
        self.assertIn("held A · sentinels only", "\n".join(summary(record, SOURCE)))
        forward = next(e for e in record["events"] if e.get("label") == "FORWARD")
        forward["clients"]["A"]["hex"] = b"FORWARD".hex()
        with self.assertRaisesRegex(ValueError, "outward request"):
            summary(record, SOURCE)

    def test_verified_queue_can_be_lost_and_effective_features_can_change(self):
        record = json.loads((ROOT / "evidence/E14.json").read_bytes())
        next(e for e in record["events"] if e.get("label") == "queued")["hex"] = ""
        client = next(e for e in record["events"] if e["kind"] == "membership")["clients"]["B"]
        client["features"].append("hyperlinks")
        lines = "\n".join(summary(record, SOURCE))
        self.assertIn("9 pending before departure · 0 read afterwards", lines)
        self.assertIn("after B left · silent", lines)
        self.assertIn("effective features differ", lines)
        client["features"] = []
        with self.assertRaisesRegex(ValueError, "Unknown features"):
            summary(record, SOURCE)

    def test_process_exit_is_required_in_the_fixed_gate_study(self):
        record = json.loads((ROOT / "evidence/E14.json").read_bytes())
        record["events"][-1]["server_exited"] = False
        with self.assertRaisesRegex(ValueError, "server_exited"):
            summary(record, SOURCE)

    def test_partial_queue_and_separately_encoded_suffix(self):
        record = json.loads((ROOT / "evidence/E14.json").read_bytes())
        events = record["events"]
        next(e for e in events if e["kind"] == "queue")["pending"] = 1
        output = next(e for e in events if e.get("label") == "SHOWTWO")["clients"]["B"]
        output["hex"] = bytes.fromhex(output["hex"]).replace(b"]END", b"]\033[0mEND").hex()
        lines = "\n".join(summary(record, SOURCE))
        self.assertIn("pending count differs", lines)
        self.assertIn("after B left · intact", lines)

    def test_cross_reader_and_clock_consistency(self):
        record = json.loads((ROOT / "evidence/E14.json").read_bytes())
        events = record["events"]
        output = next(e for e in events if e.get("label") == "SHOWONE")["clients"]["B"]
        original = output["hex"]
        output["hex"] += " 0d1b5b4b"
        with self.assertRaisesRegex(ValueError, "Noncanonical hex"):
            summary(record, SOURCE)
        output["hex"] = original
        held = next(i for i, e in enumerate(events) if e.get("label") == "held")
        events[held]["ns"] = events[held - 1]["ns"] + 1
        with self.assertRaisesRegex(ValueError, "Impossible read interval"):
            summary(record, SOURCE)
