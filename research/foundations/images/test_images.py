from pathlib import Path
import json
import unittest

from read import compare


class Images(unittest.TestCase):
    def setUp(self):
        self.runs = [json.loads(Path(__file__).with_name(f"E35{arm}.json").read_bytes()) for arm in "ab"]
        self.arms = self.runs[1]["runs"]["tmux"]["child"]["arms"]

    def test_delayed_loss_after_success(self):
        self.arms[1]["redraw"] = self.arms[1]["before"]
        result = compare(*self.runs)["tmux"]["shared"]
        self.assertEqual(result["reply"], "OK")
        self.assertEqual(result["states"][2], "absent")

    def test_bad_reference(self):
        self.arms[0]["placed"]["pixels"] = 1
        with self.assertRaisesRegex(ValueError, "inline"):
            compare(*self.runs)

    def test_extra_message(self):
        self.arms[1]["replies"] += "20"
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            compare(*self.runs)

    def test_incomplete(self):
        with self.assertRaisesRegex(ValueError, "missing run"):
            compare(self.runs[0])

    def test_stale_image(self):
        self.arms[2]["before"] = self.arms[1]["placed"]
        with self.assertRaisesRegex(ValueError, "uncleared"):
            compare(*self.runs)
