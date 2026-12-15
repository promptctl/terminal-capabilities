"""Challenge WSL identity, paired source bytes and cleanup in E25."""
import contextlib
import io
from pathlib import Path
import unittest

import read

HERE = Path(__file__).resolve().parent


class WslReaderTests(unittest.TestCase):
    def setUp(self):
        self.record = read.load(HERE / "E25.json")
        self.host = self.record["host_harness"]
        self.desktop = self.record["frontend_attempts"]["mintty"]

    def pair(self):
        return read.load(HERE.parent / "linux" / "evidence" / "ubuntu-24.04" / "E23.json")

    def test_renders_failed_setup_without_a_pair_claim(self):
        self.record.update(wsl={"status": "failed_setup", "failure_stage": "rootfs_download"},
                           host_harness={"status": "not_attempted"}, frontend_attempts={},
                           process_stream_control={"status": "not_attempted"},
                           cleanup={"status": "not_applicable"})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(self.record, self.pair())
        self.assertIn("setup failure stage=rootfs_download", output.getvalue())
        self.assertIn("same_probe_bytes=not_observed", output.getvalue())

    def test_observed_child_requires_the_measured_distribution(self):
        self.record["wsl"]["status"] = "failed_setup"
        with self.assertRaisesRegex(ValueError, "installation"):
            read.validate(self.record)

    def test_pair_requires_exactly_one_native_case(self):
        pair = self.pair()
        pair["runs"] = []
        with self.assertRaises(ValueError):
            read.find_native_probe(pair)

    def test_broken_pair_digest_is_reported_invalid(self):
        pair = self.pair()
        pair["collector_digests"]["probe.py"] = "b" * 64
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "digests"):
                read.render(self.record, pair)

    def test_observed_frontend_screenshot_digest_matches_file(self):
        read.validate(self.record, HERE)
        self.desktop["screenshot"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "screenshot digest"):
            read.validate(self.record, HERE)

    def test_missing_generation(self):
        del self.record["wsl"]["generation"]
        with self.assertRaisesRegex(ValueError, "generation"):
            read.validate(self.record)

    def test_initial_grid_is_a_control(self):
        self.host["result"]["initial_cells"]["columns"] = 79
        with self.assertRaisesRegex(ValueError, "resize"):
            read.validate(self.record)

    def test_foreground_input_requires_its_own_restoration(self):
        self.desktop["probe"]["termios_restored"] = False
        with self.assertRaisesRegex(ValueError, "mintty"):
            read.validate(self.record)

    def test_cleanup_includes_unpaired_launches(self):
        self.record["frontend_attempts"]["vscode_wsl"]["cleanup"]["process_exited"] = False
        with self.assertRaisesRegex(ValueError, "process exit"):
            read.validate(self.record)

    def test_unregister_is_independent_of_child_exit(self):
        self.record["cleanup"]["isolated_distro_unregistered"] = False
        with self.assertRaisesRegex(ValueError, "unregister"):
            read.validate(self.record)

    def test_rejects_wrong_schema(self):
        self.record["schema"] = "future"
        with self.assertRaisesRegex(ValueError, "schema"):
            read.validate(self.record)
