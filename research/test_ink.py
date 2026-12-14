"""Check contrary delivery and output without a terminal or a real clock."""
import unittest
from read_ink import echo_control, replay


def sample():
    events = [
        [0, "entry", "1b5b3f3075"], [1, "output", "1b5b3f75"], [2, "response", "1b5b3f3075"],
        [3, "output", b"\033[?2026hPick x\033[?2026l".hex()],
        [330_000_000, "release", "1b5b3f3075"], [600_000_000, "active", "1b5b3f3075"],
        [600_000_001, "key", "78"], [620_000_000, "after", "1b5b3f3175"]]
    return dict(exit=0, restored=True, events=events, stderr_hex="", app=dict(mode="auto", keys=[]))


class Ink(unittest.TestCase):
    def test_short_relay_hold_can_still_deliver_a_late_answer(self):
        case = sample()
        case["events"][2][0] = 300_000_000
        case["events"][3][0] = 301_000_000
        with self.assertRaisesRegex(ValueError, "interval"):
            replay("prompt", case)

    def test_printable_copy_split_across_reads(self):
        case = sample()
        case["events"][3:5] = [
            [3, "release", "1b5b3f3075"], [4, "output", b"^[".hex()],
            [5, "output", b"[?0u\033[?2026hPick x\033[?2026l".hex()]]
        self.assertIn("printable copies before frame 1", replay("echo", case))

    def test_echo_contrast_needs_stable_flags(self):
        cases = dict(echo=dict(echo_mask=8, lflags=[10]*3), quiet=dict(echo_mask=8, lflags=[2]*3))
        self.assertIn("on 0xa", echo_control(cases))
        cases["echo"]["lflags"][-1] = 2
        with self.assertRaisesRegex(ValueError, "during delivery"):
            echo_control(cases)

    def test_piped_cursor_restoration_survives(self):
        record = dict(sample(), stderr_hex="1b5b3f323568")
        self.assertIn("piped stderr 1b5b3f323568", replay("held", record))
        with self.assertRaisesRegex(ValueError, "stderr"):
            replay("held", dict(record, stderr_hex="78"))

    def test_contrary_outcome(self):
        line = replay("held", sample())
        self.assertIn("flags [0, 0, 1]", line)
        self.assertIn("hook []", line)

    def test_failed_intervention_or_frame(self):
        for index, field, value in [(4, 0, 199_000_000), (4, 2, "1b5b3f3175"), (3, 2, "78")]:
            case = sample()
            case["events"][index][field] = value
            with self.assertRaises(ValueError):
                replay("held", case)
