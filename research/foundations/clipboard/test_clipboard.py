import json
import unittest
from pathlib import Path

from read import compare


class Clipboard(unittest.TestCase):
    def setUp(self):
        self.run_data = json.loads(Path(__file__).with_name("E32.json").read_bytes())

    def test_distinct_effects_for_each_visible_reply(self):
        groups = compare(self.run_data)
        self.assertEqual(set(groups["read/empty"]), {"empty", "write-only", "neither", "unavailable"})
        self.assertEqual(set(groups["read/silent"]), {"filtered", "unsupported"})
        self.assertEqual(groups["write/silent"]["write-only"], ["allowed", "updated"])
        self.assertEqual(groups["write/silent"]["read-only"], ["denied", "unchanged"])

    def test_prompt_or_refusal_cannot_be_inferred_from_a_missing_reply(self):
        row = next(r for r in self.run_data["results"] if r["policy"] == "neither")
        row["responses"] = ["cursor"]
        self.assertIn("neither", compare(self.run_data)["read/silent"])

    def test_dead_parser_is_not_a_negative(self):
        self.run_data["results"][-1]["responses"] = []
        with self.assertRaisesRegex(ValueError, "round trip"):
            compare(self.run_data)

    def test_uncleared_provider(self):
        self.run_data["results"][0]["cleared"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            compare(self.run_data)
