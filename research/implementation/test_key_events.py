"""Counterexamples for E61's changed outcomes and withdrawn controls."""
import copy
import json
from pathlib import Path
import unittest

from key_events_read import outcome, read

ROOT = Path(__file__).parents[1]


def records():
    return [json.loads((ROOT / "evidence/E61d.json").read_bytes()),
            json.loads((ROOT / "evidence/E18.json").read_bytes()),
            json.loads((ROOT / "evidence/E19.json").read_bytes()),
            json.loads((ROOT / "foundations/input/E31c.json").read_bytes()),
            json.loads((ROOT / "evidence/E61g.json").read_bytes())]


class KeyEventsReaderTest(unittest.TestCase):
    def setUp(self):
        self.evidence, self.e18, self.e19, self.e31c, self.e61g = records()

    def replay(self, evidence=None, e31c=None, termios=None):
        return read(evidence or self.evidence, self.e18, self.e19, e31c or self.e31c,
                    proxy_record=termios or self.e61g, termios_record=termios or self.e61g)

    def test_changed_public_event_changes_interpretation_with_wire_intact(self):
        attempt = copy.deepcopy(self.evidence["runs"]["direct"]["child"]
                                ["modes"]["kitty_events"]["events"]["ctrl_c"])
        self.assertTrue(attempt["raw_hex"])
        self.assertEqual(outcome(attempt), "public-event")
        attempt["callbacks"] = []
        self.assertEqual(outcome(attempt), "wire-only")

    def test_broken_original_screen_control_withdraws_comparison(self):
        broken = copy.deepcopy(self.evidence)
        broken["runs"]["direct"]["child"]["primary_after"] = ""
        with self.assertRaisesRegex(ValueError, "original screen or mode was not restored"):
            self.replay(evidence=broken)

    def test_broken_E31c_host_encoding_control_withdraws_prior_comparison(self):
        broken = copy.deepcopy(self.e31c)
        broken["runs"]["direct-late"]["child"]["events"] = [
            [time, kind, "78" if kind == "host-ctrl+a" else value]
            for time, kind, value in broken["runs"]["direct-late"]["child"]["events"]]
        with self.assertRaisesRegex(ValueError, r"host Ctrl\+A encodings changed"):
            self.replay(e31c=broken)

    def test_broken_query_only_control_withdraws_E61(self):
        broken = copy.deepcopy(self.evidence)
        broken["runs"]["direct"]["child"]["query_only_after"]["reply_hex"] = "1b5b3f3375"
        with self.assertRaisesRegex(ValueError, "query changed keyboard mode"):
            self.replay(evidence=broken)

    def test_broken_substantive_terminal_flag_control_withdraws_cleanup_claim(self):
        broken = copy.deepcopy(self.e61g)
        broken["runs"]["tmux"]["child"]["termios_substantive_flags_restored"] = False
        with self.assertRaisesRegex(ValueError, "substantive terminal flags were not restored"):
            self.replay(termios=broken)


if __name__ == "__main__":
    unittest.main()
