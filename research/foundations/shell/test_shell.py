import json
from pathlib import Path
import unittest

from read import compare, EMBEDDED


class Selection(unittest.TestCase):
    def setUp(self):
        self.runs = [json.loads(Path(__file__).with_name("E34" + c + ".json").read_bytes()) for c in "abc"]
        self.changed = self.runs[2]["runs"][EMBEDDED]["child"]

    def test_no_effect_admissible(self):
        self.changed["navigation"] = self.runs[1]["runs"]["explicit-pane"]["child"]["navigation"]
        rows = compare(*self.runs)
        self.assertEqual(rows[EMBEDDED]["jumps"], rows["explicit-pane"]["jumps"])

    def test_command_changed(self):
        self.changed["stages"][-1]["status"][-1] = 0
        with self.assertRaisesRegex(ValueError, "command"):
            compare(*self.runs)

    def test_changed_wire(self):
        self.changed["stages"][-1]["shell"].append("A")
        with self.assertRaisesRegex(ValueError, "unmatched"):
            compare(*self.runs)

    def test_failed_positive(self):
        self.runs[1]["runs"]["host-pane"]["child"]["navigation"][0]["line"] = ""
        with self.assertRaisesRegex(ValueError, "positive"):
            compare(*self.runs)
