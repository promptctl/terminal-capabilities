import json
import unittest
from pathlib import Path

from read import compare, products, TARGET


class Terminal(unittest.TestCase):
    def setUp(self):
        self.run_data = json.loads(Path(__file__).with_name("E26.json").read_bytes())

    def test_same_payload_different_recipient(self):
        rows = compare(self.run_data)
        self.assertEqual(rows["reuse / decline"]["label"], [dict(uri=TARGET, accepted=True)])
        self.assertEqual(rows["reuse / accept"]["plain"], [dict(uri=TARGET, accepted=True)])
        for name in ("move", "fresh"):
            self.assertEqual(rows[name + " / decline"]["label"], [dict(uri=TARGET, accepted=False)])
            self.assertEqual(rows[name + " / accept"]["plain"], [])

    def test_live_display_can_outgrow_its_writer(self):
        before, held, after = compare(self.run_data)["dimensions"]
        self.assertEqual(held["writer"], before["writer"])
        self.assertNotEqual(held["widget"][:2], held["writer"][:2])
        self.assertEqual(after["widget"][:2], after["writer"][:2])
        self.assertTrue(held["reply_matches_widget"])

    def test_a_different_click_changes_the_conclusion(self):
        self.run_data["cases"][2]["clicks"][1][1] = []
        self.assertEqual(compare(self.run_data)["reuse / accept"]["plain"], [])

    def test_lost_input(self):
        self.run_data["relay"]["steps"][1]["receiver"]["received"] = ""
        with self.assertRaisesRegex(ValueError, "return path"):
            compare(self.run_data)

    def test_product_controls_are_independent(self):
        record = json.loads(Path(__file__).with_name("products.json").read_bytes())
        observed = products(record)
        self.assertIn("excluded", observed["code"])
        self.assertTrue(observed["jupyter"]["cursor_control"])
        record["hosts"]["jupyter"]["after"]["marker"] = 0
        with self.assertRaisesRegex(ValueError, "stripe"):
            products(record)

    def test_old_hit_does_not_count_as_a_new_positive(self):
        self.run_data["cases"][-3]["clicks"][1][1] = []
        with self.assertRaisesRegex(ValueError, "fresh"):
            compare(self.run_data)
