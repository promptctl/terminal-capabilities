import hashlib
import json
from pathlib import Path
import unittest

from position_read import read

HERE = Path(__file__).parent


class Position(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE.parent / "evidence/E51.json").read_bytes())
        self.pane = self.record["runs"]["tmux"]["child"]

    def test_recorder_and_boundary(self):
        self.assertEqual(hashlib.sha256((HERE / "position.py").read_bytes()).hexdigest(),
                         self.record["recorder_sha256"])
        self.assertEqual(hashlib.sha256((HERE.parent / "foundations/surface.py").read_bytes()).hexdigest(),
                         self.record["harness_sha256"])
        self.assertEqual(read(self.record)["tmux"][2], [5, 81])

    def test_changed_pending_wrap(self):
        self.pane["steps"][2]["reply"] = b"\x1b[6;1R".hex()
        self.assertEqual(read(self.record)["tmux"][2], [6, 1])

    def test_lost_reset(self):
        self.pane["reset"]["reply"] = ""
        with self.assertRaisesRegex(ValueError, "reset"):
            read(self.record)
