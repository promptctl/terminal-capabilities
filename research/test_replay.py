"""Offline checks for the first controlled pair, including counterexamples."""
import hashlib
import json
import unittest
from pathlib import Path

from replay import replay

ROOT = Path(__file__).parent


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.run_data = json.loads((ROOT / "evidence/E01.json").read_text())

    def test_recorded_runs(self):
        # [LAW:verifiable-goals] A new recorder must not invalidate historical observations.
        for name, digest in (
            ("E01", "6bc1f0d4bb21a4e4df791da869ead0050685955483dc89edd207e1bb80989c7b"),
            ("E02", "b059804e6a96faf2678095f6909414648a567d52b1c820f789ce7d143ea1bcee"),
        ):
            raw = (ROOT / f"evidence/{name}.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            data = json.loads(raw)
            self.assertEqual(replay(data), "Q01.1 / M01.1 / tmux 3.8a / control silent / "
                             "configured 1212/3434/5656 / observed contrast")

    def test_alternate_colour_distinguishes_a_fixed_answer(self):
        run = json.loads((ROOT / "evidence/E03.json").read_text())
        self.assertIn("1212/3434/5656, abab/cdcd/efef / observed contrast", replay(run))
        run["alternate"]["reply_hex"] = run["configured"]["reply_hex"]
        self.assertIn("different observation", replay(run))
        run["alternate"]["tmux"] = "3.3"
        with self.assertRaisesRegex(ValueError, "mismatched alternate"):
            replay(run)

    def test_control_also_answers(self):
        self.run_data["control"]["reply_hex"] = self.run_data["configured"]["reply_hex"]
        self.assertIn("different observation", replay(self.run_data))

    def test_unexpected_colour(self):
        self.run_data["configured"]["reply_hex"] = b"\x1b]11;rgb:aaaa/bbbb/cccc\x1b\\".hex()
        self.assertIn("different observation", replay(self.run_data))

    def test_unknown_result(self):
        for value in ("", "1b5d3131", "1b5b63"):
            self.run_data["configured"]["reply_hex"] = value
            self.assertIn("inconclusive", replay(self.run_data))

    def test_invalid_run(self):
        for field, value in (("window_style", "default"), ("attached", 1),
                             ("elapsed_ms", 50), ("restored", False), ("reply_hex", " ")):
            case = dict(self.run_data["configured"], **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay(dict(self.run_data, configured=case))
        with self.assertRaises(ValueError):
            replay(dict(self.run_data, method="M01.2"))


if __name__ == "__main__":
    unittest.main()
