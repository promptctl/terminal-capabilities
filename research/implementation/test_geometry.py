"""Changing an answer must differ from breaking the observer."""
import json
from pathlib import Path
import unittest

from geometry_read import read
from windows_read import read as windows


def record(name):
    return json.loads((Path(__file__).parents[1] / "evidence" / (name + ".json")).read_bytes())


class Geometry(unittest.TestCase):
    def test_pilot_excluded(self):
        with self.assertRaisesRegex(ValueError, "cleanup"):
            read(record("E58"))

    def test_changed_report_preserves_marker(self):
        data = record("E58b")
        step = data["steps"][1]
        step["widget"]["answers"][-1] = b"\x1b[8;21;79t".hex()
        step["received"]["received"] = "".join(step["widget"]["answers"])
        sample = read(data)[1]
        self.assertFalse(sample["grid_matches"])
        self.assertEqual(sample["cells"], [79, 21])
        self.assertEqual(sample["marker"], [80, 21])

    def test_zero_and_absent_pixels(self):
        data = record("E58b")
        step = data["steps"][0]
        step["widget"]["answers"][1:3] = [b"\x1b[4;0;0t".hex()]
        step["received"]["received"] = "".join(step["widget"]["answers"])
        sample = read(data)[0]
        self.assertTrue(sample["grid_matches"])
        self.assertIsNone(sample["css_matches"])
        self.assertIsNone(sample["product_matches"])

    def test_controls(self):
        data = record("E58b")
        data["steps"][0]["widget"]["rows"][0] = "X"
        with self.assertRaisesRegex(ValueError, "marker"):
            read(data)
        data = record("E58b")
        data["steps"][-1]["received"]["received"] = ""
        with self.assertRaisesRegex(ValueError, "return path"):
            read(data)

    def test_editor_clipping_does_not_erase_grid_reports(self):
        data = record("E48b")
        editor = next(case for case in data["cases"] if case["case"] == "vscode-wsl")
        editor["host"]["first"]["patches"][0][2] -= 3
        first, second = windows(data)["vscode-wsl"]["samples"]
        self.assertIsNone(first["pixels"])
        self.assertEqual(first["report"], [81, 34])
        self.assertEqual(first["writer"], first["report"])
        self.assertEqual(round(second["pixels"][0]), 59)
