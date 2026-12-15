import json
from pathlib import Path
import unittest

from paste_read import read


class Picker(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((Path(__file__).parents[1] / "evidence/E42.json").read_bytes())

    def test_faults_are_independent(self):
        rows = read(self.record)
        self.assertTrue(all(r["output_matches"] and r["flags_same"] for r in rows))
        self.assertEqual([r["case"] for r in rows if not r["paste_same"]], ["restore", "write-restore"])
        self.assertEqual(rows[-1]["result_status"], rows[-1]["restoration_error"])

    def test_valid_paste_and_pipe_changes_survive(self):
        row = self.record["trials"][0]
        row["next"]["data"] = "OTHER"
        row["result_pipe"] = b"alpha\n".hex()
        result = read(self.record)[0]
        self.assertFalse(result["paste_same"])
        self.assertFalse(result["output_matches"])
        self.assertTrue(result["mode_same"])

    def test_unpaired_control_fails(self):
        self.record["trials"][1]["consumer"]["received"] = ""
        with self.assertRaisesRegex(ValueError, "reply path"):
            read(self.record)
