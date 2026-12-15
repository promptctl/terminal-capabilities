"""M22.1 counterexamples use event order, independent of scheduler speed."""
import unittest
from read_native import caller, exchange


class Native(unittest.TestCase):
    def test_split_and_delayed_replies(self):
        row = dict(request=b"\x1b[?2026h\x1b[?u\x1b[c".hex(), written_ns=1,
                   close_ns=300_000_001, closed_ns=300_000_005, end_ns=600_000_000,
                   early=[[20, "1b5b3f"]], late=[[310_000_000, b"0u\x1b[?1;2c".hex()]])
        result = exchange(row, "keyboard", "update")
        self.assertIn("?0u split", result)
        self.assertIn("?1;2c after", result)
        with self.assertRaisesRegex(ValueError, "partial"):
            exchange(dict(row, late=[]), "keyboard", "update")
        with self.assertRaisesRegex(ValueError, "Short"):
            exchange(dict(row, end_ns=400_000_000), "keyboard", "update")
        with self.assertRaisesRegex(ValueError, "wrong side"):
            exchange(dict(row, early=[[350_000_000, "1b"]]), "keyboard", "update")

    def test_api_error_and_late_input_are_separate(self):
        row = dict(open_ns=1, call_ns=2, return_ns=50, frame_ns=51, close_ns=52,
                   result="error Other", remaining=[[4, "1b5b3f3075"]],
                   exit=0, settings_unchanged=True, observed_ns=300_000_000)
        self.assertIn("error Other", caller(row, "inside"))
        self.assertIn("successor ?0u", caller(row, "inside"))
        self.assertIn("unsupported", caller(dict(row, result="unsupported"), "inside"))
        with self.assertRaisesRegex(ValueError, "schedule"):
            caller(row, "before")
        with self.assertRaisesRegex(ValueError, "changed"):
            caller(dict(row, settings_unchanged=False), "inside")
