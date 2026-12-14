"""Check contrary delivery and output without a terminal or a real clock."""
import unittest
from read_ink import replay


def sample():
    events = [
        [0, "entry", "1b5b3f3075"], [1, "output", "1b5b3f75"], [2, "response", "1b5b3f3075"],
        [3, "output", b"\033[?2026hPick x\033[?2026l".hex()],
        [330_000_000, "release", "1b5b3f3075"], [600_000_000, "active", "1b5b3f3075"],
        [600_000_001, "key", "78"], [620_000_000, "after", "1b5b3f3175"]]
    return dict(exit=0, restored=True, events=events, app=dict(mode="auto", keys=[]))


class Ink(unittest.TestCase):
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
