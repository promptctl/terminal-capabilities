"""Counterexamples for the kernel console observations."""
import copy
import json
from pathlib import Path
import unittest

from read import console_summary


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((Path(__file__).parent / "evidence/E23b.json").read_bytes())

    def test_change_the_answer_without_changing_the_controls(self):
        summary = console_summary(self.record)
        self.assertIn("attributes 4, 7", summary)
        self.record["guest"]["queries"][3]["response_hex"] = "1b5d31303b7267623a652f652f6507"
        self.record["guest"]["before_hex"] = "1950060258075907"
        revised = console_summary(self.record)
        self.assertIn("attributes 7, 7", revised)
        self.assertIn("rgb:e/e/e", revised)

    def test_invalid_console_or_query_comparison(self):
        for key, value in [("active", 2), ("kd_mode", 1), ("before_hex", "1950050258045907"),
                           ("termios_after", ""), ("grid", [80, 25])]:
            with self.subTest(key), self.assertRaises(ValueError):
                case = copy.deepcopy(self.record)
                case["guest"][key] = value
                console_summary(case)
        for index, key, value in [(0, "response_hex", "1b5b313b3152"), (3, "elapsed_ns", 0),
                                  (5, "response_hex", "78")]:
            with self.subTest(index), self.assertRaises(ValueError):
                case = copy.deepcopy(self.record)
                case["guest"]["queries"][index][key] = value
                console_summary(case)
