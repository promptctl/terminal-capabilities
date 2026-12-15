import json
from pathlib import Path
import unittest

from pilot_read import read


class Adoption(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).parents[1] / "evidence/E43.json").read_bytes())

    def test_delivery_and_exit_are_different_outcomes(self):
        rows = read(self.data)
        self.assertTrue(all(row["key_order"] and row["line_intact"] for row in rows))
        self.assertTrue(all(stream["decision_matches"] for row in rows for stream in row["streams"]))
        self.assertEqual([row["case"][0] for row in rows if not row["exit_restored"]], ["TTP", "TPT", "PTP"])
        self.assertEqual([row["line"] for row in rows if row["case"][2]], ["1b5b343b31524e4558540a"])

    def test_changed_link_and_key_order_are_observations(self):
        row = self.data["trials"][0]
        row["streams"][1]["grid"]["rows"][1]["links"][2] = None
        row["child"]["keys"].reverse()
        result = read(self.data)[0]
        self.assertEqual(result["streams"][1]["hits"], [0, 4, 5])
        self.assertFalse(result["key_order"])

    def test_failed_interventions_and_extra_input_consumers_are_invalid(self):
        row = self.data["trials"][0]
        for source, key, replacement in [(row["streams"][1], "tail", "1b5b366e"), (row, "cleanup", False),
                                         (row["child"], "listeners", 2), (row, "released_ns", 1)]:
            prior = source[key]
            source[key] = replacement
            with self.assertRaises(ValueError):
                read(self.data)
            source[key] = prior
