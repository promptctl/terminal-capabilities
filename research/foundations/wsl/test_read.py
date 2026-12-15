import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import read


def probe(case, digest="a" * 64):
    return {
        "case": case, "schema": "promptctl-linux-probe/1", "collector_sha256": digest,
        "source_versions": {"distro": {"id": "ubuntu", "version_id": "24.04"}, "kernel": "test"},
        "controlling_tty": "controlling-tty", "controlling_tty_cells_before": {"columns": 80, "rows": 24},
        "controlling_tty_cells_after": {"columns": 100, "rows": 32}, "resize_observation": {"status": "observed"},
        "termios_restored": True, "cleanup": {"status": "completed"},
        "child_exit": {"status": "completed"},
        "ordinary_input": {"status": "observed", "response_hex": "78"},
        "queries": {"cursor_position": {"status": "silent", "response_hex": ""}},
    }


class WslReaderTests(unittest.TestCase):
    def record(self):
        return {
            "evidence": "E25", "question": "Q13.1", "schema": "promptctl-wsl-evidence/1",
            "utc": "2026-01-01T00:00:00Z", "wsl": {"status": "failed_setup", "failure_stage": "rootfs_download", "probe_collector_sha256": "a" * 64},
            "host_harness": {"status": "not_attempted", "result": {"status": "failed_setup"}, "probe": None},
            "cleanup": {"status": "not_applicable", "isolated_distro_unregistered": False},
        }

    def pair(self, digest="a" * 64):
        return {"evidence": "E23", "schema": "promptctl-linux-evidence/1", "collector_digests": {"probe.py": digest},
                "runs": [{"case": read.NATIVE_CASE, "probe": probe(read.NATIVE_CASE, digest)}]}

    def complete_record(self):
        record = self.record()
        record["wsl"] = {"status": "observed", "generation": 2,
                         "ubuntu_release": {"id": "ubuntu", "version_id": "24.04"},
                         "install_source": "https://releases.ubuntu.com/24.04.5/ubuntu.wsl",
                         "install_digest_sha256": "a" * 64,
                         "probe_collector_sha256": "a" * 64}
        record["host_harness"] = {"status": "observed", "result": {
            "status": "observed", "resize": {"status": "observed"},
            "input": {"status": "observed", "stimulus_hex": "78"},
            "initial_cells": {"columns": 80, "rows": 24},
            "output_redactions": {"osc8_numeric_ids": 0, "length_preserved": True},
            "requested_cells": {"columns": 100, "rows": 32},
            "cleanup": {"status": "completed"}}, "probe": probe("wsl-conpty")}
        record["cleanup"] = {"status": "completed", "isolated_distro_unregistered": True}
        return record

    def test_renders_failed_setup_and_side_by_side_pair(self):
        record = self.record()
        record["host_harness"] = {"status": "observed", "result": {
            "status": "observed", "resize": {"status": "observed"},
            "input": {"status": "observed", "stimulus_hex": "78"},
            "initial_cells": {"columns": 80, "rows": 24},
            "output_redactions": {"osc8_numeric_ids": 0, "length_preserved": True},
            "requested_cells": {"columns": 100, "rows": 32},
            "cleanup": {"status": "completed"}}, "probe": probe("wsl-conpty")}
        record["cleanup"] = {"status": "completed", "isolated_distro_unregistered": True}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(record, self.pair())
        self.assertIn("setup failure stage=rootfs_download", output.getvalue())
        self.assertIn("same_probe_bytes=True", output.getvalue())
        self.assertIn("endpoints differ", output.getvalue())

    def test_pair_requires_exactly_one_native_case(self):
        with self.assertRaises(ValueError):
            read.find_native_probe({"evidence": "E23", "schema": "promptctl-linux-evidence/1", "runs": []})

    def test_broken_pair_digest_is_reported_invalid(self):
        record = self.record()
        record["host_harness"] = {"status": "observed", "result": {
            "status": "observed", "resize": {"status": "observed"},
            "input": {"status": "observed", "stimulus_hex": "78"},
            "initial_cells": {"columns": 80, "rows": 24},
            "output_redactions": {"osc8_numeric_ids": 0, "length_preserved": True},
            "requested_cells": {"columns": 100, "rows": 32},
            "cleanup": {"status": "completed"}}, "probe": probe("wsl-conpty")}
        record["cleanup"] = {"status": "completed", "isolated_distro_unregistered": True}
        record["comparison"] = {"sentinel": "preserve"}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(ValueError):
                read.render(record, self.pair("b" * 64))
        self.assertEqual(record["comparison"], {"sentinel": "preserve"})

    def test_observed_frontend_screenshot_digest_matches_file(self):
        record = self.record()
        record["cleanup"] = {"status": "completed", "isolated_distro_unregistered": True}
        record["frontend_attempts"] = {"windows_terminal": {
            "status": "observed", "ready_marker": {"status": "observed"},
            "synthetic_input": {"status": "observed"}, "cleanup": {"status": "completed"},
            "probe": probe("windows-terminal-wsl"),
            "screenshot": {"status": "observed", "file": "windows-terminal-wsl.png"},
        }}
        with tempfile.TemporaryDirectory() as directory:
            screenshot = Path(directory) / "windows-terminal-wsl.png"
            screenshot.write_bytes(b"synthetic PNG fixture")
            record["frontend_attempts"]["windows_terminal"]["screenshot"]["sha256"] = hashlib.sha256(screenshot.read_bytes()).hexdigest()
            read.validate(record, directory)
            record["frontend_attempts"]["windows_terminal"]["screenshot"]["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                read.validate(record, directory)

    def test_complete_wsl_bridge_rejects_missing_generation_and_initial_grid(self):
        record = self.complete_record()
        read.validate(record)
        del record["wsl"]["generation"]
        with self.assertRaises(ValueError):
            read.validate(record)
        record = self.complete_record()
        record["host_harness"]["result"]["initial_cells"]["columns"] = 79
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_wrong_schema(self):
        record = self.record()
        record["schema"] = "future"
        with self.assertRaises(ValueError):
            read.validate(record)


if __name__ == "__main__":
    unittest.main()
