"""Counterexample tests for native tmux feature evidence replay."""
import copy
import json
import unittest
from pathlib import Path

import read_native


EVIDENCE = Path(__file__).with_name("E28c.json")


class NativeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(EVIDENCE.read_text())

    def test_recorded_outcomes_and_unapplied_request_are_valid(self):
        errors, accepted, excluded = read_native.validate(copy.deepcopy(self.record))
        self.assertEqual(errors, [])
        self.assertEqual(len(accepted), 3)
        self.assertIn(("3.4", "hyperlinks", True), accepted)
        self.assertNotIn(("3.3a", "hyperlinks", False), accepted)
        self.assertEqual(excluded, [("3.3a", "hyperlinks", True)])

    def test_fresh_recorder_schema_is_valid_without_publication_correction(self):
        fresh = copy.deepcopy(self.record)
        fresh.pop("capture_correction")
        fresh.pop("capture_recorder_sha256")
        errors, accepted, excluded = read_native.validate(fresh)
        self.assertEqual(errors, [])
        self.assertEqual(len(accepted), 3)
        self.assertEqual(len(excluded), 1)

    def test_changed_valid_raw_outcome_is_accepted(self):
        changed = copy.deepcopy(self.record)
        case = next(c for c in changed["cases"] if c["version"] == "tmux 3.3a" and c["feature_requested"] == "default")
        raw = bytes.fromhex(case["output_hex"])
        link = b"\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\"
        case["output_hex"] = (link + raw).hex()
        case["osc8_delivered"] = True
        errors, accepted, _ = read_native.validate(changed)
        self.assertEqual(errors, [])
        self.assertIn(("3.3a", "default", True), accepted)

    def test_changed_raw_outcome_without_matching_summary_is_rejected(self):
        changed = copy.deepcopy(self.record)
        case = next(c for c in changed["cases"] if c["version"] == "tmux 3.3a" and c["feature_requested"] == "default")
        case["output_hex"] = (b"\x1b]8;id=sample;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\" +
                              bytes.fromhex(case["output_hex"])).hex()
        errors, _, _ = read_native.validate(changed)
        self.assertTrue(any("delivery summary contradicts raw bytes" in error for error in errors))

    def test_missing_adjacent_control_is_rejected(self):
        changed = copy.deepcopy(self.record)
        changed["cases"][0]["output_hex"] = bytes.fromhex(changed["cases"][0]["output_hex"]).replace(b"SAFE_CONTROL", b"NO_CONTROL").hex()
        errors, _, _ = read_native.validate(changed)
        self.assertTrue(any("raw neighboring control absent" in error for error in errors))

    def test_claiming_unapplied_feature_is_rejected(self):
        changed = copy.deepcopy(self.record)
        case = next(c for c in changed["cases"] if c["version"] == "tmux 3.3a" and c["feature_requested"] == "hyperlinks")
        case["feature_applied"] = True
        case["delivery_eligible"] = True
        case["feature_control_failure"] = None
        errors, _, _ = read_native.validate(changed)
        self.assertTrue(any("feature" in error for error in errors))

    def test_cleanup_failure_is_rejected(self):
        changed = copy.deepcopy(self.record)
        changed["cases"][0]["server_cleaned"] = False
        errors, _, _ = read_native.validate(changed)
        self.assertTrue(any("cleanup failed" in error for error in errors))

    def test_changed_feature_readback_is_a_valid_counterexample(self):
        changed = copy.deepcopy(self.record)
        case = next(c for c in changed["cases"] if c["version"] == "tmux 3.3a" and c["feature_requested"] == "hyperlinks")
        features = case["observed_client_features"] + ["hyperlinks"]
        case["client_report"] = "xterm-256color|80|24|" + ",".join(features)
        case["observed_client_features"] = features
        case["feature_applied"] = True
        case["delivery_eligible"] = True
        case["feature_control_failure"] = None
        errors, accepted, excluded = read_native.validate(changed)
        self.assertEqual(errors, [])
        self.assertIn(("3.3a", "hyperlinks", False), accepted)
        self.assertEqual(excluded, [])


if __name__ == "__main__":
    unittest.main()
