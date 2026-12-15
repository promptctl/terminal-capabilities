import json
from pathlib import Path
import unittest

from style_read import read, TARGET


ROOT = Path(__file__).parents[1]


class StyleReaderTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "evidence/E41.json").read_bytes())
        self.rows = self.record["rows"]

    def test_link_and_style_evidence_are_separate(self):
        observed = read(self.record)
        self.assertEqual(observed["activations"], [[TARGET]] * 5)
        self.assertEqual(observed["exact_hits"], 5)
        pixels = observed["changed_pixels_by_scanline"]
        self.assertEqual(set(pixels["SS"]), {22, 23})
        self.assertEqual(set(pixels["DD"]), {22, 23})
        self.assertEqual(set(pixels["CC"]), {22, 23, 24})
        self.assertEqual(pixels["]END"], {})
        self.assertEqual([cell[0] for cell in observed["cells"][:8]], [0, 1, 1, 2, 2, 3, 3, 0])

    def test_changed_effect_is_still_a_result(self):
        effect = self.rows[4]
        effect["clicks"][1] = ["https://example.org/changed"]
        effect["cells"][3][0] = 1
        effect["pixels"] = self.rows[2]["pixels"]
        observed = read(self.record)
        self.assertEqual(observed["activations"][0], ["https://example.org/changed"])
        self.assertEqual(observed["exact_hits"], 4)
        self.assertEqual(observed["cells"][3][0], 1)
        self.assertEqual(observed["changed_pixels_by_scanline"]["SS"], {})

    def test_failed_pointer_pilot_is_excluded(self):
        with self.assertRaisesRegex(ValueError, "activated plain or cleared"):
            read(json.loads((ROOT / "failed/E41-pointer.json").read_bytes()))

    def test_failed_control_is_rejected(self):
        for i, field, value in [(0, "clicks", [[]] * 10), (1, "pixels", self.rows[0]["pixels"]),
                                (2, "grid", [0, 0]), (3, "marker", "WIPE1"),
                                (4, "via", [0, 0]), (5, "frame", "")]:
            with self.subTest(i=i, field=field):
                prior = self.rows[i][field]
                self.rows[i][field] = value
                with self.assertRaises(ValueError):
                    read(self.record)
                self.rows[i][field] = prior


if __name__ == "__main__":
    unittest.main()
