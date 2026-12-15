import json
from pathlib import Path
import unittest

from read import compare, container, load

ROOT = Path(__file__).resolve().parent
FILES = [ROOT / f"E27{s}.json" for s in "abc"]


class Receiver(unittest.TestCase):
    def setUp(self):
        self.runs = [json.loads(f.read_bytes()) for f in FILES]
        self.browser = json.loads((ROOT / "clicks.json").read_bytes())

    def test_bound_inputs(self):
        result = load(FILES, ROOT / "clicks.json")
        self.assertEqual(result["tmux"][1]["writer"][:2], [40, 24])
        self.assertEqual(result["tmux"][1]["outer"], [80, 24])
        self.assertIsNone(result["ssh-pipe"][0]["ctty"])
        with self.assertRaisesRegex(ValueError, "wrong replay"):
            load(FILES[::-1], ROOT / "clicks.json")

    def test_changed_activation(self):
        self.browser["receivers"]["tmux"][0]["clicks"][1][1] = []
        row = compare(self.runs, self.browser)["tmux"][0]
        self.assertEqual((row["link"], row["label"]), ("scoped", []))

    def test_missing_stage(self):
        self.runs[1]["cases"]["tmux"]["frames"].pop()
        with self.assertRaisesRegex(ValueError, "stage order"):
            compare(self.runs, self.browser)

    def test_bad_response(self):
        self.runs[0]["cases"]["ssh-pipe"]["writer"]["stages"][0]["received"][0][1] += "41"
        with self.assertRaisesRegex(ValueError, "unexpected response"):
            compare(self.runs, self.browser)

    def test_failed_setup_without_replacement(self):
        with self.assertRaisesRegex(ValueError, "missing path"):
            compare(self.runs[:2], self.browser)

    def test_same_container_requires_the_pair(self):
        record = json.loads((ROOT / "container.json").read_bytes())
        self.assertEqual(len(container(record)), 2)
        record["measurements"][0]["output"] = record["measurements"][1]["output"]
        with self.assertRaisesRegex(ValueError, "container description"):
            container(record)
