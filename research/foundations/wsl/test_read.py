import contextlib
import io
import unittest

import read


def probe(case, digest="a" * 64):
    return {
        "case": case, "schema": "promptctl-linux-probe/1", "collector_sha256": digest,
        "source_versions": {"distro": {"id": "ubuntu", "version_id": "24.04"}, "kernel": "test"},
        "controlling_tty": "controlling-tty", "controlling_tty_cells_before": {"columns": 80, "rows": 24},
        "controlling_tty_cells_after": {"columns": 100, "rows": 32}, "resize_observation": {"status": "observed"},
        "termios_restored": True, "cleanup": {"status": "completed"},
        "ordinary_input": {"status": "observed", "response_hex": "78"},
        "queries": {"cursor_position": {"status": "silent", "response_hex": ""}},
    }


class WslReaderTests(unittest.TestCase):
    def record(self):
        return {
            "evidence": "E25", "question": "Q13.1", "schema": "promptctl-wsl-evidence/1",
            "utc": "2026-01-01T00:00:00Z", "wsl": {"status": "failed_setup", "failure_stage": "rootfs_download"},
            "host_harness": {"status": "not_attempted", "result": {"status": "failed_setup"}, "probe": None},
            "cleanup": {"status": "not_applicable", "isolated_distro_unregistered": False},
        }

    def pair(self, digest="a" * 64):
        return {"evidence": "E23", "schema": "promptctl-linux-evidence/1", "collector_digests": {"probe.py": digest},
                "runs": [{"case": read.NATIVE_CASE, "probe": probe(read.NATIVE_CASE, digest)}]}

    def test_renders_failed_setup_and_side_by_side_pair(self):
        record = self.record()
        record["host_harness"] = {"status": "observed", "result": {"status": "observed"}, "probe": probe("wsl-conpty")}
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
        record["host_harness"] = {"status": "observed", "result": {"status": "observed"},
                                  "probe": probe("wsl-conpty")}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(record, self.pair("b" * 64))
        self.assertIn("same_probe_bytes=False", output.getvalue())
        self.assertEqual(record["comparison"]["pair_status"], "invalid_control")

    def test_rejects_wrong_schema(self):
        record = self.record()
        record["schema"] = "future"
        with self.assertRaises(ValueError):
            read.validate(record)


if __name__ == "__main__":
    unittest.main()
