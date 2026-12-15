"""Regression checks for Linux probe serialization using only a private PTY."""
import json
import os
import termios
import unittest

from probe import termios_summary


class TermiosSummaryTests(unittest.TestCase):
    def test_canonical_and_raw_controls_are_json_serializable(self):
        master, slave = os.openpty()
        before = termios.tcgetattr(slave)
        try:
            canonical = termios_summary(slave)
            json.dumps(canonical)

            raw = termios.tcgetattr(slave)
            raw[3] &= ~(termios.ICANON | termios.ECHO | termios.ISIG)
            raw[6][termios.VMIN] = 1
            raw[6][termios.VTIME] = 0
            termios.tcsetattr(slave, termios.TCSANOW, raw)
            raw_summary = termios_summary(slave)
            json.dumps(raw_summary)

            self.assertIsInstance(canonical["vmin"], int)
            self.assertIsInstance(canonical["vtime"], int)
            self.assertIsInstance(raw_summary["vmin"], int)
            self.assertIsInstance(raw_summary["vtime"], int)
        finally:
            termios.tcsetattr(slave, termios.TCSANOW, before)
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    unittest.main()
