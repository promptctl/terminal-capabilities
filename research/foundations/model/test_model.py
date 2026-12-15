import json
import unittest
from pathlib import Path

from read import compare, embedded


class Projection(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(Path(__file__).with_name("E21.json").read_bytes())
        self.data = self.record["slices"]

    def test_recipient_contrasts(self):
        rows = compare(self.record)
        self.assertEqual(rows["E15 machine"]["possible"], ["valid JSON", "invalid JSON"])
        self.assertEqual(rows["E15 link"]["possible"], ["framed", "escaped"])
        self.assertEqual(rows["E14 clients"]["possible"], ["target on wire", "no matching target"])
        self.assertEqual(rows["E19 output"]["possible"], ["^[[?0u", ""])
        self.assertEqual(rows["E16/E20 edit"]["possible"], ["410142", "4241"])
        for key, row in rows.items():
            if key.startswith("E17 "):
                self.assertEqual(row["possible"], [("supported", False), ("error", True)])
        self.assertEqual([k for k, r in rows.items() if not r["separates"]], ["E11 attribution"])
        self.assertEqual(rows["E11 attribution"]["possible"], ["release.1", "release.2"])

    def test_outcomes_can_converge(self):
        self.data["E20"]["cases"][1]["value"] = "410142"
        edited = compare(self.record)["E16/E20 edit"]
        self.assertEqual(edited["possible"], ["410142"])
        self.assertFalse(edited["separates"])

    def test_cleanup_required(self):
        self.data["E17"][0]["calls"]["inside"]["settings_unchanged"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            compare(self.record)

    def test_partial_stream_is_not_an_invalid_document(self):
        self.data["E15"]["merged/missing"]["sinks"]["merged"]["eof"] = False
        with self.assertRaisesRegex(ValueError, "incomplete sink"):
            compare(self.record)

    def test_wrong_generation_of_clients(self):
        self.data["E14"][0]["same_pane"] = False
        with self.assertRaisesRegex(ValueError, "pane"):
            compare(self.record)

    def test_changed_history(self):
        self.data["E11"]["held"][11][2] = "1b5b63"
        with self.assertRaisesRegex(ValueError, "unmatched control"):
            compare(self.record)

    def test_reconstruction_requires_the_actual_picker(self):
        self.data["E20"]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source"):
            compare(self.record)


class Embedded(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.widget = json.loads((root / "browser/E26.json").read_bytes())
        self.provider = json.loads((root / "clipboard/E32.json").read_bytes())

    def test_identical_writer_observations(self):
        rows = embedded(self.widget, self.provider)
        self.assertEqual(rows["E32 write"]["possible"], ["updated", "unchanged"])
        self.assertEqual([c[0]["accepted"] for c in rows["E26 link"]["possible"]], [True, False])

    def test_converging_callbacks_remove_the_contrast(self):
        for row in self.widget["cases"]:
            if row["route"] == "direct" and row["active"] is False:
                row["clicks"][1][1][0]["accepted"] = False
        self.assertFalse(embedded(self.widget, self.provider)["E26 link"]["separates"])

    def test_missing_provider_control(self):
        self.provider["results"].pop()
        with self.assertRaises(ValueError):
            embedded(self.widget, self.provider)
