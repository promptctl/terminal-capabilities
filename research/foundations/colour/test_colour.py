import json
from pathlib import Path
import unittest

from read import compare


class Patch(unittest.TestCase):
    def setUp(self):
        self.run = json.loads(Path(__file__).with_name("E36.json").read_bytes())
        self.step = self.run["runs"]["tmux"]["child"]["steps"][1]

    def test_new_result_is_admissible(self):
        patches = self.step["screen"]["patches"]
        patches[0] = patches[1]
        self.step["11"]["reply"] = ""
        sample = compare(self.run)["tmux"][1]
        self.assertEqual(sample["target"], sample["plain"])
        self.assertIsNone(sample["bg"])

    def test_two_replies(self):
        self.step["10"]["reply"] *= 2
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            compare(self.run)

    def test_bad_reset(self):
        self.step["screen"]["patches"][4]["red"] = 1
        with self.assertRaisesRegex(ValueError, "controls"):
            compare(self.run)

    def test_missing_after(self):
        patches = self.step["screen"]["patches"]
        patches[5] = patches[1]
        with self.assertRaisesRegex(ValueError, "controls"):
            compare(self.run)
