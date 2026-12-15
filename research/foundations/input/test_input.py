import json
from pathlib import Path
import unittest

from read import compare


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.run = json.loads(Path(__file__).with_name("E31c.json").read_bytes())
        self.row = self.run["runs"]["ssh-stale"]["child"]

    def test_unchanged_hook_does_not_determine_keyboard_bytes(self):
        rows = compare(self.run)
        for route in ("direct-", "ssh-"):
            late, stale = (rows[route + name] for name in ("late", "stale"))
            self.assertEqual(late["hook"], stale["hook"])
            self.assertNotEqual(late["modified"], stale["modified"])
            self.assertEqual(late["successor"], stale["successor"])
            self.assertNotEqual(late["successor"], rows[route + "early"]["successor"])

    def test_effect_can_change(self):
        self.row["echo_visible"] = False
        self.assertFalse(compare(self.run)["ssh-stale"]["echo"])

    def test_dirty_cursor(self):
        self.row["blank"]["light"][0] = 665
        with self.assertRaisesRegex(ValueError, "baseline"):
            compare(self.run)

    def test_space_is_a_negative(self):
        self.row["samples"][-1]["light"][4] = 45
        with self.assertRaisesRegex(ValueError, "paint"):
            compare(self.run)

    def test_early_release(self):
        events = self.row["events"]
        ready = next(e for e in events if e[1] == "ready")
        release = next(e for e in events if e[1] == "release")
        ready[1:], release[1:] = release[1:], ready[1:]
        with self.assertRaisesRegex(ValueError, "handoff"):
            compare(self.run)

    def test_missing_successor(self):
        self.row["next"]["echo"] = False
        with self.assertRaisesRegex(ValueError, "successor"):
            compare(self.run)
