"""Challenge M08.5 without a browser, an installed package or a PTY."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "implementation"))
from activation_read import read


class Activation(unittest.TestCase):
    source, record = ROOT / "evidence/E66b.json", ROOT / "evidence/E66c.json"

    def setUp(self):
        self.data = self.source.read_bytes()
        self.run = json.loads(self.record.read_bytes())
        self.clients = {(s["path"], s["client"]): s for s in self.run["samples"]}

    def test_changed_callback_keeps_metadata_and_paint(self):
        client = self.clients["tmux", "A"]
        original = read(self.data, self.run)["tmux-A"]["reference"]
        client["clicks"][15]["hits"] = ["https://example.org/changed"]
        changed = read(self.data, self.run)["tmux-A"]["reference"]
        self.assertEqual(changed["metadata"], original["metadata"])
        self.assertEqual(changed["ink"], original["ink"])
        self.assertEqual(changed["other"], 1)
        self.assertNotEqual(changed["exact"], original["exact"])

    def test_dirty_baseline_withdraws_only_the_visual_measurement(self):
        client = self.clients["tmux", "B"]
        clean = read(self.data, self.run)["tmux-B"]["cli"]
        self.assertIsNotNone(clean["ink"])
        client["blank"] = client["painted"]
        self.assertEqual(read(self.data, self.run)["tmux-B"]["cli"], dict(clean, ink=None))

    def test_inactive_handler_is_no_control(self):
        self.clients["direct", "A"]["clicks"][15]["hits"] = []
        with self.assertRaisesRegex(ValueError, "direct handler"):
            read(self.data, self.run)

    def test_spill_to_neighbour_invalidates_clicks(self):
        self.clients["tmux", "A"]["clicks"][20]["hits"] = ["https://example.org/study"]
        with self.assertRaisesRegex(ValueError, "bracket callback"):
            read(self.data, self.run)

    def test_wrong_stream(self):
        self.clients["tmux", "A"]["stream_sha256"] = self.clients["tmux", "B"]["stream_sha256"]
        with self.assertRaisesRegex(ValueError, "wrong stream"):
            read(self.data, self.run)



class ReleaseActivation(Activation):
    source, record = ROOT / "evidence/E79b.json", ROOT / "evidence/E79c.json"


if __name__ == "__main__":
    if len(sys.argv) == 3:
        Activation.source, Activation.record = map(Path, sys.argv[1:])
        del sys.argv[1:]
    unittest.main()
