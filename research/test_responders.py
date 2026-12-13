"""Unit checks for the transcript's fixed protocol and classification."""

import unittest

from research.responders import PROBES, classify, truncated_frame


class ProbeContractTests(unittest.TestCase):
    def test_nine_requests_match_experiment_two_order(self):
        self.assertEqual(
            [name for name, _ in PROBES],
            ["xtversion", "da1", "decrqm_2004", "decrqm_2026", "decrqm_2027",
             "keyboard_flags", "background", "xtgettcap_tn", "cursor_position"],
        )
        self.assertEqual(PROBES[0][1], b"\x1b[>0q")
        self.assertEqual(PROBES[1][1], b"\x1b[c")
        self.assertEqual(PROBES[2][1], b"\x1b[?2004$p")
        self.assertEqual(PROBES[5][1], b"\x1b[?u")
        self.assertEqual(PROBES[6][1], b"\x1b]11;?\x07")
        self.assertEqual(PROBES[7][1], b"\x1bP+q544e\x1b\\")
        self.assertEqual(PROBES[8][1], b"\x1b[6n")
        self.assertEqual(len(PROBES), 9)

    def test_silence_mode_zero_and_mode_two_are_distinct(self):
        self.assertEqual(classify("decrqm_2027", b""), "silence")
        self.assertEqual(classify("decrqm_2027", b"\x1b[?2027;0$y"), "status_0")
        self.assertEqual(classify("decrqm_2004", b"\x1b[?2004;2$y"), "status_2")
        self.assertEqual(classify("decrqm_2004", b"\x1b[?2004;1$y"), "other_reply")
        self.assertEqual(classify("decrqm_2004", b"\x1b[?2027;2$y"), "other_reply")

    def test_bounded_capture_rejects_incomplete_control_frames(self):
        self.assertTrue(truncated_frame(b"\x1b[?2004;"))
        self.assertTrue(truncated_frame(b"\x1bP>|tmux"))
        self.assertTrue(truncated_frame(b"\x1b]11;rgb:1234"))
        self.assertFalse(truncated_frame(b"\x1b[?2004;2$y"))
        self.assertFalse(truncated_frame(b"\x1bP>|tmux 3.8a\x1b\\"))


if __name__ == "__main__":
    unittest.main()
