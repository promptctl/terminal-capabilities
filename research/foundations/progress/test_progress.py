import json
import unittest
from pathlib import Path

from read import compare


class Surface(unittest.TestCase):
    def setUp(self):
        self.run_data = json.loads(Path(__file__).with_name("E33.json").read_bytes())

    def test_notifications_persist_through_clear(self):
        result = compare(self.run_data)
        self.assertEqual(result["notification"]["alerts"], [1, 2, 3, 4])
        self.assertEqual(result["progress"]["progress"], [
            [30, "running"], [30, "running"], [30, "error"], [None, ""]])
        self.assertEqual(result["none"], result["filtered"])
        self.assertEqual(result["none"]["alerts"], [0] * 4)
        for arm in result.values():
            self.assertEqual(arm["replies"], [0] * 4)

    def test_same_handler_events_can_hide_a_stuck_bar(self):
        self.run_data["results"][0]["steps"][-1]["progress"] = 30
        result = compare(self.run_data)["progress"]
        self.assertEqual(result["progress"][-1][0], 30)
        self.assertEqual(result["callbacks"], [1] * 4)

    def test_missing_frame_control(self):
        self.run_data["results"][-1]["steps"][1]["marker"] = "X"
        with self.assertRaisesRegex(ValueError, "following text"):
            compare(self.run_data)
