import hashlib
import json
from pathlib import Path
import unittest

from advance_read import read as advance
from logical_read import read as logical
from palette_read import read as palette

HERE = Path(__file__).parent


def record(name):
    return json.loads((HERE.parent / "evidence" / (name + ".json")).read_bytes())


class Presentation(unittest.TestCase):
    def test_sources(self):
        for key, tool in [("E55", "implementation/palette.py"), ("E56a", "implementation/advance.py"),
                          ("E56b", "display/width.mjs")]:
            run = record(key)
            self.assertEqual(run["recorder_sha256"], hashlib.sha256((HERE.parent / tool).read_bytes()).hexdigest())
            if "harness_sha256" in run:
                self.assertEqual(run["harness_sha256"],
                                 hashlib.sha256((HERE.parent / "foundations/surface.py").read_bytes()).hexdigest())

    def test_custom_palette_and_failed_restoration(self):
        run = record("E55")
        result = palette(run)
        self.assertEqual(result["direct"]["popped"], result["direct"]["custom"])
        self.assertEqual(result["tmux"]["popped"], result["tmux"]["changed"])
        steps = run["runs"]["direct"]["child"]["steps"]
        steps["popped"]["reply"] = steps["changed"]["reply"]
        self.assertNotEqual(palette(run)["direct"]["popped"], result["direct"]["custom"])
        steps["restored"]["reply"] = steps["changed"]["reply"]
        with self.assertRaisesRegex(ValueError, "final restoration"):
            palette(run)

    def test_missing_original_means_no_preview(self):
        run = record("E55")
        row = run["runs"]["tmux"]["child"]
        row["steps"]["initial"]["reply"] = ""
        with self.assertRaisesRegex(ValueError, "without original"):
            palette(run)
        row["steps"] = {"initial": row["steps"]["initial"]}
        self.assertIn("skipped", palette(run)["tmux"])

    def test_cursor_after_flag(self):
        run = record("E56a")
        self.assertEqual(advance(run)["direct"]["🇺🇸"][1][0], [6, 5])
        row = run["runs"]["direct"]["child"]
        row["samples"][-2]["sample"]["reply"] = b"\x1b[6;3R".hex()
        self.assertEqual(advance(run)["direct"]["🇺🇸"][1][0], [6, 3])
        row["end"]["reply"] = ""
        with self.assertRaisesRegex(ValueError, "cursor control"):
            advance(run)

    def test_logical_copy_is_independent(self):
        run = record("E57")
        self.assertTrue(all(all(fields.values()) for fields in logical(run).values()))
        row = run["runs"]["tmux"]
        row["mixed"]["copied"] = row["mixed"]["copied"][::-1]
        result = logical(run)["tmux"]
        self.assertTrue(result["selected"])
        self.assertFalse(result["copied"])
        row["control"]["copied"] = ""
        with self.assertRaisesRegex(ValueError, "adjacent marker"):
            logical(run)
