import copy
import json
import unittest
from pathlib import Path

import read

DATA = json.loads(Path(__file__).with_name("E28.json").read_text())
RECORDER = Path(__file__).with_name("collect.py").read_bytes()


class ReplayTests(unittest.TestCase):
    def test_record_replays(self):
        self.assertEqual(read.validate(copy.deepcopy(DATA), RECORDER), [])

    def test_unsubstantiated_delivery_is_rejected(self):
        item = copy.deepcopy(DATA)
        off = next(c for c in item["cases"] if c["version"] == "tmux 3.3" and c["setting"] == "off")
        off["link_uri_delivered"] = True
        self.assertTrue(any("raw delivered bytes" in e for e in read.validate(item, RECORDER)))
        off["output_hex"] = (read.LINK + bytes.fromhex(off["output_hex"])).hex()
        self.assertEqual(read.validate(item, RECORDER), [])

    def test_grid_scope_is_derived_from_cells(self):
        data = json.loads(Path(__file__).with_name("E28b.json").read_bytes())
        old, new = read.link_cells(data).values()
        self.assertEqual(old, {})
        self.assertEqual(new, {i: ("sample", "https://synthetic.invalid/id") for i in range(2, 7)})
        row = data["runs"][0]["rows"][0]
        row[0]["extra"] = data["runs"][1]["rows"][0][1]["extra"]
        changed, _ = read.link_cells(data).values()
        self.assertEqual(changed, {1: new[2]})
        row[7]["c"] = "?"
        with self.assertRaisesRegex(ValueError, "sample cells missing"):
            read.link_cells(data)

    def test_build_change_cannot_pose_as_an_option_contrast(self):
        data = copy.deepcopy(DATA)
        data["cases"][2]["binary_sha256"] = "0" * 64
        self.assertTrue(any("varies across settings" in e for e in read.validate(data, RECORDER)))

    def test_raw_output_cannot_be_relabelled(self):
        item = copy.deepcopy(DATA)
        on = next(c for c in item["cases"] if c["version"] == "tmux 3.3" and c["setting"] == "on")
        on["output_hex"] = bytes.fromhex(on["output_hex"]).replace(b"synthetic.invalid", b"removed.invalid").hex()
        self.assertTrue(any("raw delivered bytes" in e for e in read.validate(item, RECORDER)))

    def test_failed_neighbor_control_rejected(self):
        item = copy.deepcopy(DATA)
        item["cases"][0]["output_hex"] = bytes.fromhex(item["cases"][0]["output_hex"]).replace(b"SAFE_CONTROL", b"BAD_CONTROL").hex()
        self.assertTrue(any("raw neighboring control absent" in e for e in read.validate(item, RECORDER)))

    def test_missing_case_rejected(self):
        item = copy.deepcopy(DATA)
        item["cases"].pop()
        errors = read.validate(item, RECORDER)
        self.assertTrue(any("case set incomplete" in e for e in errors))
        self.assertTrue(any("expected cases not all present" in e for e in errors))

    def test_option_registration_is_not_delivery(self):
        item = copy.deepcopy(DATA)
        old = next(c for c in item["cases"] if c["version"] == "tmux 3.2a")
        old["option_supported"] = True
        self.assertTrue(any("option support disagrees" in e for e in read.validate(item, RECORDER)))

    def test_collector_digest_rejected(self):
        self.assertTrue(any("collector digest mismatch" in e for e in read.validate(copy.deepcopy(DATA), b"changed")))


if __name__ == "__main__":
    unittest.main()
