import json
from pathlib import Path
import unittest

from desktop_read import read


def record(suffix):
    return json.loads((Path(__file__).parents[1] / ("evidence/E46" + suffix + ".json")).read_bytes())


class Desktop(unittest.TestCase):
    def test_title_and_visible_pixels_are_independent(self):
        for suffix in ("a", "b"):
            runs = read(record(suffix))
            self.assertFalse(runs["konsole-direct"]["contains"])
            self.assertTrue(all(runs["konsole-direct"]["composite"]))
            self.assertEqual(runs["alacritty-tmux"]["input"], "78")
            self.assertEqual(runs["kitty-direct-pixels"]["before"], {"columns": 8, "rows": 1})
            self.assertEqual(runs["kitty-direct"]["before"], {"columns": 80, "rows": 24})
            self.assertTrue(all(runs["kitty-direct"]["client"]))
            self.assertEqual(runs["kitty-direct"]["composite"], [0, 0])

    def test_missed_cursor_and_changed_valid_colour_remain_visible(self):
        sample = record("b")
        row = next(r for r in sample["trials"] if r["case"] == "ptyxis-direct")
        row["composite"]["gold"] = {"bounds": None, "count": 0}
        result = read(sample)["ptyxis-direct"]
        self.assertFalse(result["cursor_valid"])
        self.assertEqual(result["input"], "78")
        self.assertEqual(result["composite"][1], 0)

    def test_no_positive_without_pairing_or_compositor(self):
        sample = record("a")
        sample["trials"][0]["new_windows"] = 2
        result = read(sample)["gnome-terminal-direct"]
        self.assertIn("incomplete", result)
        self.assertNotIn("composite", result)
        sample["compositor"] = False
        with self.assertRaisesRegex(ValueError, "composited"):
            read(sample)

    def test_later_position_needs_the_same_foreground_child(self):
        data = record("d")
        row = next(r for r in data["trials"] if r["case"] == "ptyxis-direct")
        later = row["child"]["settled"]
        result = read(data)["ptyxis-direct"]
        self.assertFalse(result["cursor_valid"])
        self.assertTrue(result["exact"])
        later["cpr"]["response_hex"] = "1b5b313b3152"
        changed = read(data)["ptyxis-direct"]
        self.assertFalse(changed["exact"])
        self.assertEqual(changed["later"], "1b5b313b3152")
        later["foreground"] = False
        self.assertNotIn("later", read(data)["ptyxis-direct"])

    def test_failed_read_is_distinct_from_silence(self):
        data = record("c")
        request = data["trials"][0]["child"]["settled"]["cpr"]
        request.update(status="silent", response_hex="")
        self.assertEqual(read(data)["gnome-terminal-direct"]["later"], "")
        request["status"] = "failed_setup"
        with self.assertRaisesRegex(ValueError, "failed second read"):
            read(data)

    def test_relative_and_absolute_crop_locations(self):
        data = record("e")
        results = read(data)
        kitty = results["kitty-direct"]
        self.assertEqual(kitty["displacement"], [1, 20])
        self.assertEqual(kitty["composite"], [0, 0])
        self.assertEqual(kitty["aligned"], [648, 670])
        self.assertTrue(kitty["match"])
        row = next(r for r in data["trials"] if r["case"] == "kitty-direct")
        row["aligned"]["blue"]["bounds"] = [1, 0, 37, 18]
        self.assertFalse(read(data)["kitty-direct"]["match"])

    def test_all_aligned_captures_and_undisplaced_control(self):
        for suffix in ("f", "g"):
            runs = read(record(suffix))
            for name, result in runs.items():
                self.assertNotIn("incomplete", result)
                self.assertTrue(result["match"])
                self.assertEqual(result["input"], "78")
                if name.startswith("ptyxis-"):
                    self.assertEqual(result["displacement"], [0, 0])
                    self.assertEqual(result["composite"], result["aligned"])
        sample = record("f")
        sample["trials"][0]["closed"] = False
        broken = read(sample)["gnome-terminal-direct"]
        self.assertNotIn("match", broken)
        self.assertNotIn("cursor_valid", broken)
