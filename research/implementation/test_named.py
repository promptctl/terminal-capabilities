"""Change the result on intact controls, then withdraw the comparison."""
import hashlib
import json
from pathlib import Path
import unittest

from named_read import read

HERE = Path(__file__).parent


class Advertisement(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE.parent / "evidence/E50.json").read_bytes())
        self.direct = self.record["runs"]["direct"]["child"]
        self.pane = self.record["runs"]["tmux"]["child"]

    def test_sources_and_contrast(self):
        for script, digest in [(HERE / "named.py", self.record["recorder_sha256"]),
                               (HERE.parent / "foundations/surface.py", self.record["harness_sha256"]),
                               (HERE.parent / "foundations/colour/collect.py", self.direct["pixels_sha256"])]:
            self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), digest)
        result = read(self.record)
        self.assertEqual(result["direct"]["TN"], "hex:" + b"xterm-kitty".hex())
        self.assertEqual(result["direct"]["NoSuchC2"], "refused")
        self.assertEqual(result["tmux"]["Smulx"], "silent")
        self.assertEqual(result["tmux"]["red"], 210)

    def test_effect_independent_of_advertisement(self):
        self.direct["named"][1]["reply"] = b"\x1bP1+r536d756c78=61\x1b\\".hex()
        self.pane["screen"]["patches"][1] = self.pane["screen"]["patches"][0]
        result = read(self.record)
        self.assertEqual(result["direct"]["Smulx"], "hex:61")
        self.assertEqual(result["tmux"]["red"], 0)

    def test_lost_neighbour(self):
        self.pane["screen"]["patches"][2]["red"] = 5
        with self.assertRaisesRegex(ValueError, "patch control"):
            read(self.record)

    def test_wrong_echo(self):
        self.direct["named"][1]["reply"] = self.direct["named"][0]["reply"]
        with self.assertRaisesRegex(ValueError, "echo mismatch"):
            read(self.record)
