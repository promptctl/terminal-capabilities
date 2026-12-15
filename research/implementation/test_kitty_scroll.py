"""Counterexamples for matched replies, independent raster motion and cleanup."""
import hashlib
import json
from pathlib import Path
import unittest

from kitty_scroll_read import read

HERE = Path(__file__).parent


class KittyScroll(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE.parent / "evidence/E73d.json").read_bytes())
        self.direct = self.record["runs"]["direct"]
        self.normal = self.direct["child"]["normal"]
        self.quiet = self.direct["child"]["quiet"]

    def test_observed_contrast(self):
        for path, digest in ((HERE / "kitty_scroll.py", "recorder_sha256"),
                             (HERE.parent / "foundations/surface.py", "harness_sha256")):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), self.record[digest])
        result = read(self.record)
        self.assertEqual(result["replies"]["normal"], dict(query="OK", transfer="OK"))
        self.assertEqual(result["replies"]["quiet"], dict(query=None, transfer=None))
        expected = dict(query="absent", placed="placed", scrolled="scrolled", deleted="absent")
        for observer in ("kitty", "quartz"):
            self.assertEqual(result["surfaces"][observer], dict(normal=expected, quiet=expected))

    def test_accepted_image_stays_put_while_text_moves(self):
        self.normal["scrolled"]["kitty"]["box"] = self.normal["placed"]["kitty"]["box"]
        result = read(self.record)
        self.assertEqual(result["replies"]["normal"]["transfer"], "OK")
        self.assertEqual(result["surfaces"]["kitty"]["normal"]["scrolled"], "placed")
        self.assertEqual(result["surfaces"]["quartz"]["normal"]["scrolled"], "scrolled")

    def test_current_frame_with_persistent_tile(self):
        for key in ("box", "pixels"):
            self.quiet["deleted"]["kitty"][key] = self.quiet["scrolled"]["kitty"][key]
        self.assertEqual(read(self.record)["surfaces"]["kitty"]["quiet"]["deleted"], "scrolled")

    def test_stale_frame(self):
        self.quiet["deleted"]["quartz"]["marker"] = [255, 0, 0]
        surfaces = read(self.record)["surfaces"]
        self.assertIn("stale frame", surfaces["quartz"]["excluded"])
        self.assertEqual(surfaces["kitty"]["quiet"]["deleted"], "absent")
        self.quiet["deleted"]["kitty"]["marker"] = [255, 0, 0]
        with self.assertRaisesRegex(ValueError, "no calibrated surface.*stale frame"):
            read(self.record)

    def test_failed_text_scroll_despite_image_movement(self):
        self.normal["scrolled"]["lines"] = self.normal["placed"]["lines"]
        with self.assertRaisesRegex(ValueError, "text movement"):
            read(self.record)

    def test_foreign_reply(self):
        self.normal["placed"]["reply"] = b"\x1b_Gi=72;OK\x1b\\\x1b[8;1R".hex()
        with self.assertRaisesRegex(ValueError, "image response"):
            read(self.record)

    def test_error_after_cursor_is_not_silence(self):
        self.quiet["query"]["reply"] = b"\x1b[3;5R\x1b_Gi=72;EINVAL:bad format\x1b\\".hex()
        self.assertEqual(read(self.record)["replies"]["quiet"]["query"], "EINVAL:bad format")

    def test_cleanup(self):
        self.direct["removed"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            read(self.record)
