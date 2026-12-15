"""Reader checks against one retained E62 collection."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mouse_read import Invalid, interpret_case, read


RESEARCH = Path(__file__).resolve().parents[1]


def fixture(path=RESEARCH / "evidence/E62d.json"):
    return json.loads(path.read_bytes())


def append_event(case, stimulus, data):
    segment = next(row["segment"] for row in case["stimuli"] if row["id"] == stimulus)
    row = next(row for row in case["app"]["segments"] if row["index"] == segment)
    row["input_hex"] += data.hex()


class MouseReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = fixture()

    def test_fixture(self):
        self.assertEqual(len(read(copy.deepcopy(self.record), fixture_e22())["cases"]), 13)

    def test_changed_click_bytes_change_interpreted_events(self):
        case = copy.deepcopy(next(row for row in self.record["cases"]
                                 if row["id"] == "sgr-1002" and row["route"] == "direct"))
        before = interpret_case(case)["events"]["press-release"]
        append_event(case, "press-release", b"\x1b[<0;4;4M")
        after = interpret_case(case)["events"]["press-release"]
        self.assertEqual(len(after), len(before) + 1)

    def test_broken_stationary_control_rejects_comparison(self):
        case = copy.deepcopy(next(row for row in self.record["cases"]
                                 if row["id"] == "sgr-1003" and row["route"] == "direct"))
        append_event(case, "stationary", b"\x1b[<32;7;4M")
        with self.assertRaises(Invalid):
            interpret_case(case)

    def test_changed_mode_report_changes_the_result(self):
        case = copy.deepcopy(next(row for row in self.record["cases"]
                                 if row["id"] == "sgr-1002" and row["route"] == "direct"))
        mode = next(row for row in case["app"]["queries_after_set"] if row["mode"] == 1002)
        mode["status"] = 2
        mode["reply_hex"] = bytes.fromhex("1b5b3f313030323b327924").hex()
        with self.assertRaises(Invalid):
            interpret_case(case)


def fixture_e22():
    return json.loads((RESEARCH / "foundations/macos/E22.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
