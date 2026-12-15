import copy
import json
import unittest
from pathlib import Path

import read

ROOT = Path(__file__).resolve().parent


class WidgetReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((ROOT / "E30.json").read_text())

    def test_record_replays_all_exit_and_report_cases(self):
        rows = read.summary(copy.deepcopy(self.record))
        self.assertEqual(len(rows), 7)
        by_id = {row["id"]: row for row in rows}
        self.assertEqual(by_id["accept-forward"]["accepted_hex"], "707265666978627261766f410142")
        self.assertEqual(by_id["accept-withhold"]["accepted_hex"], "42707265666978627261766f41")
        self.assertEqual(by_id["cancel-forward"]["accepted_hex"], "707265666978410142")
        self.assertEqual(by_id["interrupt-withhold"]["accepted_hex"], "4270726566697841")

    def test_changed_accepted_line_is_a_result(self):
        record = copy.deepcopy(self.record)
        record["cases"][0]["accepted_hex"] = b"prefixbravoA".hex()
        self.assertEqual(read.summary(record)[0]["accepted_hex"], b"prefixbravoA".hex())

    def test_summary_flag_cannot_hide_failed_restore(self):
        record = copy.deepcopy(self.record)
        record["cases"][0]["termios_after_picker"]["lflag"] = 0
        with self.assertRaisesRegex(ValueError, "PTY settings"):
            read.summary(record)

    def test_missing_generated_mode_report_is_rejected(self):
        record = copy.deepcopy(self.record)
        case = next(item for item in record["cases"] if item["id"] == "accept-withhold")
        case["events"] = [event for event in case["events"]
                          if not (event["kind"] == "terminal_reply" and event["phase"] == "fzf-query")]
        with self.assertRaisesRegex(ValueError, "response was not observed"):
            read.summary(record)

    def test_withheld_mode_report_must_be_removed_from_transmitted_bytes(self):
        record = copy.deepcopy(self.record)
        case = next(item for item in record["cases"] if item["id"] == "accept-withhold")
        reply = next(event for event in case["events"]
                     if event["kind"] == "terminal_reply" and event["phase"] == "fzf-query")
        reply["sent_hex"] = reply["generated_hex"]
        reply["withheld_hex"] = ""
        with self.assertRaisesRegex(ValueError, "withheld response was not isolated"):
            read.summary(record)

    def test_mode_command_log_must_match_recorded_bytes(self):
        record = copy.deepcopy(self.record)
        case = record["cases"][0]
        event = next(event for event in case["events"] if event["kind"] == "output"
                     and event["mode_commands"])
        event["mode_commands"] = []
        with self.assertRaisesRegex(ValueError, "Mode-command log differs"):
            read.summary(record)


if __name__ == "__main__":
    unittest.main()
