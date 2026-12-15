"""M13.7 controls and valid changes in callback identity."""
import json
from pathlib import Path
import unittest

from editor_read import read


def record(suffix="b"):
    return json.loads((Path(__file__).parents[1] / f"evidence/E47{suffix}.json").read_bytes())


class Editor(unittest.TestCase):
    def test_reversal_and_disposal(self):
        for suffix in ("a", "b", "c"):
            data = record(suffix)
            result = read(data)
            self.assertEqual([s["grid"] for s in result["sizes"]], [[112, 14], [71, 14]])
            self.assertEqual([h["pointer"] for h in result["hover"]], [False, True, False])
            events = result["provider"]["events"]
            self.assertEqual(events["positive"], events["stationary"])
            for name in ("return", "left", "right", "left-again", "right-again"):
                self.assertEqual(events[name], [])
            if suffix == "a":
                self.assertFalse(result["provider"]["new_positive"])
            else:
                self.assertTrue(result["provider"]["new_positive"])
                self.assertEqual(events["confirmed"][0]["name"], data["order"][1])
                self.assertEqual(events["plain"], [])

    def test_new_handler_can_receive_stationary_click(self):
        data = record()
        data["editor"]["callbacks"][1]["name"] = "A"
        events = read(data)["provider"]["events"]
        self.assertEqual(events["stationary"], events["confirmed"])
        self.assertNotEqual(events["stationary"], events["positive"])

    def test_ownership_and_cleanup(self):
        for field in ("paired", "removed"):
            data = record()
            data[field] = False
            with self.assertRaises(ValueError):
                read(data)
        data = record()
        data["child"]["restored"] = False
        with self.assertRaisesRegex(ValueError, "teardown"):
            read(data)

    def test_same_stripe_but_no_second_control(self):
        data = record()
        data["child"]["sizes"][1]["reply"] = ""
        result = read(data)
        self.assertNotIn("provider", result)
        self.assertEqual(result["sizes"][1]["grid"], [71, 14])
        data = record()
        data["empty"]["raster"]["count"] = 3248
        self.assertNotIn("provider", read(data))

    def test_early_reply_does_not_replace_a_full_read_window(self):
        data = record()
        data["child"]["sizes"][0]["elapsed_ns"] = 1
        with self.assertRaisesRegex(ValueError, "unpaired read"):
            read(data)

    def test_click_windows_and_positive(self):
        data = record()
        data["editor"]["callbacks"][0]["name"] = "A"
        self.assertIn("incomplete", read(data)["provider"])
        data["actions"][3]["first"] = 0
        with self.assertRaisesRegex(ValueError, "unassigned callback"):
            read(data)
