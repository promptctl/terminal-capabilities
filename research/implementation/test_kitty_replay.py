import hashlib
import json
import unittest

from kitty_read import compare, ROOT


class KittyReplay(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "evidence/E39.json").read_bytes())

    def test_retained_rows(self):
        tool = ROOT / "implementation/kitty_replay.py"
        self.assertEqual(hashlib.sha256(tool.read_bytes()).hexdigest(), self.record["recorder_sha256"])
        self.assertFalse(any(self.record["uninitialized"]["uri"]))
        self.assertEqual([row[2:] for row in compare(self.record)], [
            ("scoped", 3, False), ("absent", 0, False), ("scoped", 0, False),
            ("absent", 3, False), ("scoped", 3, False), ("absent", 1, True)])

    def test_failed_controls_and_changed_effect(self):
        rows = self.record["frames"]
        rows[2]["uri"][4] = None
        self.assertEqual(compare(self.record)[2][2], "other")
        rows[2]["inverse"][-1] = True
        with self.assertRaisesRegex(ValueError, "reset"):
            compare(self.record)
        rows[2]["inverse"][-1] = False
        rows[0] = self.record["uninitialized"]
        with self.assertRaisesRegex(ValueError, "direct"):
            compare(self.record)
