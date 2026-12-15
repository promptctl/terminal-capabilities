"""Challenge the link from the recorded selector handoff to the real editor."""
import json
import unittest
from pathlib import Path

from read_editor import summary

FILES = Path(__file__).resolve().parent / "evidence"
SOURCE = (FILES / "E16.json").read_bytes()


def observation():
    return json.loads((FILES / "E20.json").read_bytes())


class Editor(unittest.TestCase):
    def test_editor_repairs_the_initial_plain_state_on_both_returns(self):
        rows = summary(observation(), SOURCE)[1:]
        for action in ("accept", "cancel"):
            affected = [row for row in rows if row.startswith("withhold " + action)]
            self.assertTrue(any("prior plain · enable forwarded · sent bracketed · accepted b'A\\x01B'"
                                in row for row in affected))
            self.assertTrue(any("prior plain · enable withheld · sent plain · accepted b'BA'"
                                in row for row in affected))
        self.assertEqual(sum("accepted b'A\\x01B'" in row for row in rows), 6)

    def test_editor_outcome_independent_of_framing(self):
        data = observation()
        data["cases"][0]["value"] = b"AB".hex()
        self.assertIn("sent bracketed · accepted b'AB'", summary(data, SOURCE)[1])

    def test_missing_or_changed_controls(self):
        for index in (0, 1, 2, 3):
            data = observation()
            data["cases"][0]["events"][index][2] = "41"
            with self.subTest(index=index), self.assertRaises(ValueError):
                summary(data, SOURCE)
        with self.assertRaisesRegex(ValueError, "Wrong selector"):
            summary(observation(), SOURCE + b" ")
        data = observation()
        data["cases"].pop()
        with self.assertRaisesRegex(ValueError, "Missing editor"):
            summary(data, SOURCE)
