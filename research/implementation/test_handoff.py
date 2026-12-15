import copy
import json
from pathlib import Path
import unittest

from handoff_read import read


class HandoffReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((Path(__file__).parents[1] / "evidence/E40.json").read_bytes())

    def test_retained_record_and_changed_valid_line(self):
        baseline = read(self.record)
        self.assertEqual(len(baseline), 3)
        changed = copy.deepcopy(self.record)
        trial = changed["trials"][0]
        trial["child"]["line"] = (b"OTHER" + bytes.fromhex(trial["stimulus"])).hex()
        self.assertEqual(read(changed)[0]["line_observation"], "changed-valid-line")

    def test_echo_mutation_is_observed_and_failed_control_rejected(self):
        changed = copy.deepcopy(self.record)
        trial = changed["trials"][0]
        trial["master"] = ""
        baseline = read(self.record)[0]
        mutated = read(changed)[0]
        self.assertEqual(mutated["echo_observation"], "silent")
        self.assertNotEqual(mutated["master"], baseline["master"])
        failed = copy.deepcopy(self.record)
        failed["trials"][1]["child"]["skipped"].clear()
        with self.assertRaisesRegex(ValueError, "skip"):
            read(failed)


if __name__ == "__main__":
    unittest.main()
