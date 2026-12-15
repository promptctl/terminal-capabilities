import copy
import json
import re
import unittest
from pathlib import Path

import read

FOLDER = Path(__file__).resolve().parent
DATA = json.loads((FOLDER / "E29.json").read_text())
CORRECTION = json.loads((FOLDER / "corrections/E29-metadata.json").read_text())
ORIGINAL = (FOLDER / "corrections/E29-original.json").read_bytes()
ORIGINAL_COLLECTOR = (FOLDER / "corrections/collect-E29-original.py").read_bytes()
CURRENT_COLLECTOR = (FOLDER / "collect.py").read_bytes()


def check(data):
    return read.validate(data)


class ReplayTests(unittest.TestCase):
    def test_record_replays_with_metadata_correction(self):
        self.assertEqual(check(copy.deepcopy(DATA)), [])
        self.assertEqual(read.verify_publication((FOLDER / "E29.json").read_bytes(), CORRECTION,
                                                ORIGINAL, ORIGINAL_COLLECTOR, CURRENT_COLLECTOR), [])

    def test_fresh_capture_can_restore_flags_before_fixture_cleanup(self):
        item = copy.deepcopy(DATA)
        row = item["interactive"][0]
        row["termios_changed_fields"] = []
        row["termios_pendin_after"] = False
        self.assertEqual(check(item), [])
        self.assertIn("PENDIN False", list(read.summarize(item))[len(item["cli"])])

    def test_correction_cannot_change_a_case_even_with_a_new_digest(self):
        item = copy.deepcopy(DATA)
        item["cli"][0]["elapsed_ns"] += 1
        changed = json.dumps(item).encode()
        correction = dict(CORRECTION, corrected_record_sha256=read.digest(changed))
        self.assertIn("correction changed a recorded observation", read.verify_publication(
            changed, correction, ORIGINAL, ORIGINAL_COLLECTOR, CURRENT_COLLECTOR))

    def test_extra_repeated_case_rejected(self):
        item = copy.deepcopy(DATA)
        item["interactive"].append(item["interactive"][0])
        self.assertTrue(check(item))

    def test_changed_valid_color_outcome_is_accepted(self):
        item = copy.deepcopy(DATA)
        case = next(c for c in item["cli"] if c["name"] == "always-over-no-color")
        raw = bytes.fromhex(case["stdout_hex"])
        raw = re.sub(rb"\x1b\[[0-9;:]*m", b"", raw)
        case["stdout_hex"] = raw.hex()
        case["sgr_codes"] = read.sgr_codes(raw)
        case["color_sgr"] = read.has_color(case["sgr_codes"])
        self.assertFalse(case["color_sgr"])
        self.assertEqual(check(item), [])

    def test_broken_neighbor_control_is_rejected(self):
        item = copy.deepcopy(DATA)
        case = item["cli"][0]
        raw = bytes.fromhex(case["stdout_hex"]).replace(b"SAFE_CONTROL", b"BROKEN_CONTROL")
        case["stdout_hex"] = raw.hex()
        case["neighbor_control"] = False
        self.assertTrue(any("content control failed" in e for e in check(item)))

    def test_missing_interactive_row_is_rejected(self):
        item = copy.deepcopy(DATA)
        case = item["interactive"][0]
        raw = bytes.fromhex(case["pty_output_hex"]).replace(b"beta", b"xxxxx")
        case["pty_output_hex"] = raw.hex()
        self.assertTrue(any("rows not observed" in e for e in check(item)))

    def test_silence_case_cannot_be_relabelled_as_answered(self):
        item = copy.deepcopy(DATA)
        case = next(c for c in item["interactive"] if c["name"] == "silent-query")
        case["terminal_responses_sent"].append({"query_hex": read.MODE_QUERY.hex(), "reply_hex": read.MODE_RESET.hex()})
        self.assertTrue(any("response policy or ordered replies mismatch" in e for e in check(item)))

    def test_failed_cleanup_is_rejected(self):
        item = copy.deepcopy(DATA)
        item["interactive"][0]["termios_restored"] = False
        self.assertTrue(any("fixture not restored" in e for e in check(item)))

    def test_metadata_correction_digest_is_checked(self):
        item = copy.deepcopy(DATA)
        item["controls"]["no_terminal_responses"] = True
        self.assertTrue(any("corrected response metadata still says no responses" in e for e in check(item)))


if __name__ == "__main__":
    unittest.main()
