import json
import unittest
from pathlib import Path

from read import compare, URL


class Native(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(Path(__file__).with_name("E22.json").read_bytes())
        self.gui = self.record["hosts"]["wezterm"]

    def test_adjacent_activation_is_observable(self):
        result = compare(self.record)
        self.assertFalse(result["ghostty"]["matched_grid"])
        self.assertFalse(result["terminal"]["direct"]["initial"])
        self.assertTrue(result["terminal"]["pane"]["initial"])
        for route in ("direct", "tmux"):
            view = result["wezterm"][route + "_surface"]
            self.assertEqual(view["targets"]["label"], [URL])
            self.assertEqual(view["red_rows"], [2, 0, 5, 0])
            self.assertEqual(view["targets"]["right"], [])
            self.assertEqual(view["targets"]["neighbour"], [URL] if route == "direct" else [])

    def test_different_activation_stays_reportable(self):
        self.gui["surface"]["tmux"]["clicks"][1][1] = ["click"]
        self.assertEqual(compare(self.record)["wezterm"]["tmux_surface"]["targets"]["label"], [])

    def test_absent_event_is_not_a_negative(self):
        self.gui["surface"]["tmux"]["clicks"][1][1] = []
        with self.assertRaisesRegex(ValueError, "callback"):
            compare(self.record)

    def test_calibration_is_required(self):
        self.gui["direct"]["calibration"] = ""
        with self.assertRaisesRegex(ValueError, "coordinates"):
            compare(self.record)
