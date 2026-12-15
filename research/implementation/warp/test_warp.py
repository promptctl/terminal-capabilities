from pathlib import Path
import json
import unittest

from warp_read import read

HERE = Path(__file__).resolve().parent


class Warp(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE.parents[1] / "evidence/E45.json").read_bytes())
        self.trial = self.record["trial"]

    def test_two_routes_and_four_historical_pairs(self):
        replay = read(self.record)
        self.assertTrue(replay["matches_failed_binary"])
        self.assertEqual(replay["marker_px"], {"direct": [144, 29], "tmux": [144, 29]})
        self.assertEqual(len(replay["pairs"]), 5)
        for pair in replay["pairs"].values():
            self.assertTrue(pair["client_link"])
            for route in ("direct", "pane"):
                self.assertEqual(pair[route]["wide"], "\x1b[1;3R")
                self.assertEqual(pair[route]["emoji"], "\x1b[1;3R")
        warp = replay["pairs"]["warp"]
        self.assertEqual(warp["direct"]["initial"], "")
        self.assertEqual(warp["pane"]["initial"], "\x1b[?2004;2$y")
        self.assertEqual(warp["direct"]["sync"], "\x1b[?2026;2$y")

    def test_changed_mode_and_client_target_survive_good_controls(self):
        direct = self.trial["direct"]
        direct["queries"]["initial"]["reads"] = [[1000, b"\x1b[?2004;1$y".hex()]]
        direct["client_frame"] = direct["client_frame"].replace(b"study".hex(), b"other".hex(), 1)
        warp = read(self.record)["pairs"]["warp"]
        self.assertEqual(warp["direct"]["initial"], "\x1b[?2004;1$y")
        self.assertFalse(warp["client_link"])

    def test_missing_marker_does_not_remove_cursor_evidence(self):
        pilot = read(json.loads((HERE / "clipped.json").read_bytes()))
        self.assertIsNone(pilot["marker_px"]["tmux"])
        self.assertEqual(pilot["pairs"]["warp"]["pane"]["position"], "\x1b[3;7R")
        self.trial["direct_surface"]["before_green"] = 1
        self.assertIsNone(read(self.record)["marker_px"]["direct"])

    def test_ownership_restoration_and_timing_are_required(self):
        direct = self.trial["direct"]["queries"]
        for source, key, bad in [(self.record, "method", "M13.1"),
                                 (self.trial["launch"], "warp_ancestor", False),
                                 (self.trial["tmux"], "restored", False),
                                 (self.trial, "no_server", False),
                                 (direct["position"], "reads", []),
                                 (direct["initial"], "end_ns", 1),
                                 (direct["initial"], "request", "")]:
            old = source[key]
            source[key] = bad
            with self.assertRaises(ValueError):
                read(self.record)
            source[key] = old


if __name__ == "__main__":
    unittest.main()
