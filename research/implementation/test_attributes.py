"""Challenge M03.2 with changed effects and broken controls on copies."""
import json
from pathlib import Path
import unittest

from attributes_read import INDEXED, RGB, read


class Attributes(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((Path(__file__).parents[1] / "evidence/E54.json").read_bytes())
        self.translated = self.record["runs"]["translated"]

    def cell(self, letter):
        return next(cell for cell in self.translated["cells"] if cell["text"] == letter)

    def test_stored_colours_and_following_text(self):
        result = read(self.record)
        self.assertEqual(result["direct"]["swatches"], [[RGB, 0x5e87af], [RGB, 0x6087af]])
        self.assertIs(result["direct"]["same_index"], False)
        self.assertEqual(result["translated"]["swatches"], [[INDEXED, 67], [INDEXED, 67]])
        self.assertIs(result["translated"]["same_index"], True)
        for route in result.values():
            self.assertEqual(route["changed"], [])
            self.assertEqual(route["leaks"], [])
            self.assertTrue(route["red_curly"] and route["still_curly"])
            self.assertEqual(route["after_59"], [RGB, 0xffffff])
            self.assertIs(route["line_inherits_foreground"], False)

    def test_distinct_index_with_unchanged_controls(self):
        self.cell("T").update(fg=[INDEXED, 68], line=[INDEXED, 68])
        self.assertIs(read(self.record)["translated"]["same_index"], False)

    def test_foreground_colour_recovered_after_59(self):
        self.cell("L")["line"] = self.cell("C")["line"]
        self.assertIs(read(self.record)["translated"]["line_inherits_foreground"], True)

    def test_no_colour_intervention_leaves_reset_unmeasured(self):
        self.cell("K")["line"] = self.cell("C")["line"]
        self.assertIsNone(read(self.record)["translated"]["line_inherits_foreground"])

    def test_extra_inverse_and_leaking_reset_are_results(self):
        self.cell("C").update(underline=1, flags=["inverse"])
        self.cell("c")["flags"] = ["inverse"]
        outcome = read(self.record)["translated"]
        self.assertEqual(outcome["changed"], ["curly"])
        self.assertEqual(outcome["leaks"], ["c"])

    def test_bad_neighbour_invalidates_success(self):
        self.cell("P")["underline"] = 1
        with self.assertRaisesRegex(ValueError, "plain control"):
            read(self.record)

    def test_missing_translation(self):
        self.translated["delivered_hex"] = self.translated["input_hex"]
        with self.assertRaisesRegex(ValueError, "stimulus"):
            read(self.record)

    def test_disposal_required(self):
        self.translated["disposed"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            read(self.record)
