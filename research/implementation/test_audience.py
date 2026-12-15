import json
from pathlib import Path
import unittest

from audience_read import read


class Audience(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((Path(__file__).parents[1] / "evidence/E44.json").read_bytes())
        self.dual = self.record["trials"][-1]

    def test_same_broadcast_distinct_effects(self):
        observed = read(self.record)
        self.assertTrue(all(row["agreement"] for row in observed))
        self.assertEqual([r["delivery"] for r in observed], ["delivered", "blocked", "delivered", "delivered", "blocked"])
        self.assertEqual([r["common"] for r in observed], ["native", "text", "native", "text", "text"])
        self.assertEqual([r["reference"]["exact"] for r in observed], [5, 0, 5, 5, 0])
        for source in ("cli", "app"):
            self.assertEqual([r[source]["exact"] for r in observed], [5, 0, 5, 0, 0])

    def test_changed_target_is_an_observation(self):
        self.dual["observed"]["A"]["parser"]["grid"]["labels"][2]["links"][1] = "https://example.org/changed"
        self.assertEqual(read(self.record)[-2]["reference"], {"exact": 4, "other": 1})

    def test_missing_member_or_wrong_configuration(self):
        self.dual["members"]["B"]["features"].append("hyperlinks")
        with self.assertRaisesRegex(ValueError, "feature"):
            read(self.record)
        del self.dual["observed"]["A"]
        with self.assertRaisesRegex(ValueError, "membership"):
            read(self.record)

    def test_failed_positive(self):
        direct = self.record["trials"][0]["observed"]["A"]
        direct["parser"]["grid"]["labels"][2]["links"] = [None] * 7
        with self.assertRaisesRegex(ValueError, "positive"):
            read(self.record)
