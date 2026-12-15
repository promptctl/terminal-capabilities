"""Challenge M07.2 at the transcript boundary, without running infocmp."""
import hashlib
import json
from pathlib import Path
import unittest

from description_read import read

HERE = Path(__file__).parent


class DescriptionReaderTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE.parent / "evidence/E49c.json").read_bytes())
        self.writer = self.record["cases"][1]

    def replace(self, old, new):
        raw = bytes.fromhex(self.writer["pty_hex"])
        self.assertIn(old, raw)
        self.writer["pty_hex"] = raw.replace(old, new).hex()

    def test_replay(self):
        self.assertEqual(hashlib.sha256((HERE / "description.py").read_bytes()).hexdigest(),
                         self.record["recorder_sha256"])
        self.assertEqual(read(self.record), dict(colors=256, am=True, cursor=True, frames=2))

    def test_different_count(self):
        self.replace(b"colors#256,", b"colors#8,")
        self.assertEqual(read(self.record)["colors"], 8)

    def test_missing_label(self):
        self.replace(b"label", b"")
        with self.assertRaisesRegex(ValueError, "frame control"):
            read(self.record)

    def test_lost_tty(self):
        self.replace(b'"tty": true', b'"tty": false')
        with self.assertRaisesRegex(ValueError, "writer"):
            read(self.record)

    def test_failed_cleanup(self):
        self.record["removed"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            read(self.record)
