"""Counterexamples on copies of E71, with no live terminal."""
import json
from pathlib import Path
import unittest

from lifecycle_read import read


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1] / "evidence/E71.json").read_bytes())
        self.direct = self.data["trials"][1]["host"]

    def test_changed_status_with_working_selection_and_unchanged_exit(self):
        self.direct["jumps"][1]["status"] = "3"
        result = read(self.data)["133/direct/host"]
        self.assertEqual(result["selections"][1], [2, "STUDY> bad", "3"])
        self.assertEqual(result["ends"], ["D;0", "D;7", "D"])

    def test_failed_navigation_control(self):
        self.direct["jumps"][-1].update(start=None, text="", status="")
        with self.assertRaisesRegex(ValueError, "navigation control"):
            read(self.data)

    def test_omitted_status_and_consumed_marks(self):
        results = read(self.data)
        for protocol in ("133", "633"):
            direct = results[protocol+"/direct/host"]
            self.assertEqual(direct["selections"][0], [4, "STUDY> unknown", "unknown"])
            self.assertEqual(results[protocol+"/nested/pane"], direct)
            self.assertEqual(results[protocol+"/nested/host"]["selections"], [None]*3)
            self.assertEqual(results[protocol+"/duplicate/host"]["prompts"], 2*direct["prompts"])
            self.assertEqual(results[protocol+"/withheld/host"], dict(direct, directory="absent"))

    def test_disclosure(self):
        self.direct["diagnostics"]["directory"] = "/CWD_PRIVATE_E71"
        with self.assertRaisesRegex(ValueError, "directory disclosure"):
            read(self.data)

    def test_negative_needs_intact_text(self):
        self.data["trials"][-1]["host"]["screen"]["rows"][4] = ""
        with self.assertRaisesRegex(ValueError, "ordinary output"):
            read(self.data)

    def test_cleanup(self):
        self.direct["disposed"] = False
        with self.assertRaisesRegex(ValueError, "disposal"):
            read(self.data)
