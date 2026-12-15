import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import read


class WindowsReaderTests(unittest.TestCase):
    def record(self):
        return {
            "evidence": "E24", "question": "Q13.1",
            "schema": "promptctl-windows-evidence/1", "utc": "2026-01-01T00:00:00Z",
            "source_versions": {"windows": {"build": "26100"}, "runner_image": {"image_os": "windows-2025", "image_version": "test"}, "powershell": "7"},
            "runner_handles": {name: {"get_console_mode": False} for name in ("stdin", "stdout", "stderr")},
            "direct_console": {"status": "failed_setup", "launch": {"status": "failed_setup"}, "child": None},
            "redirected_pipes": {"status": "observed", "stdout_hex": "43385f5354444f5554", "stderr_hex": "43385f535444455252", "exit_code": 0, "child": {"case": "redirected-pipe-control", "console_redirected": {"stdin": True, "stdout": True, "stderr": True}, "synthetic_input_hex": "78", "exit_status": "observed"}},
            "conpty": {"status": "failed_setup", "host": {"status": "invalid_control", "resize": {"status": "not_attempted"}, "input": {"status": "not_attempted"}, "cleanup": {"status": "completed"}}},
            "frontends": {"windows_terminal": {"status": "not_attempted"}},
            "cleanup": {"status": "completed"},
        }

    def test_renders_failed_setup_and_pipe_control_separately(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(self.record())
        text = output.getvalue()
        self.assertIn("new console launch=failed_setup", text)
        self.assertIn("redirected-pipe control=observed", text)
        self.assertIn("synthetic ConPTY host=invalid_control", text)
        self.assertIn("windows_terminal: not_attempted", text)

    def test_rejects_other_schema(self):
        record = self.record()
        record["schema"] = "future"
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_missing_positive_console_key_marker(self):
        record = self.record()
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "handles": {name: {"get_console_mode": True, "mode_flags": 7} for name in ("stdin", "stdout", "stderr")}, "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": ""}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_observed_console_without_handle_measurements(self):
        record = self.record()
        record["cleanup"] = {"status": "completed", "collector_owned_children_closed": True}
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_observed_console_with_invalid_cleanup(self):
        record = self.record()
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "handles": {name: {"get_console_mode": True, "mode_flags": 7} for name in ("stdin", "stdout", "stderr")}, "cleanup": {"status": "failed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_passing_console_mislabeled_failed_setup(self):
        record = self.record()
        record["direct_console"] = {
            "status": "failed_setup", "launch": {"status": "observed"},
            "child": {"status": "observed", "handles": {name: {"get_console_mode": True, "mode_flags": 7} for name in ("stdin", "stdout", "stderr")}, "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_observed_console_requires_completed_collector_disposal(self):
        record = self.record()
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "handles": {name: {"get_console_mode": True, "mode_flags": 7} for name in ("stdin", "stdout", "stderr")}, "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        record["cleanup"] = {"status": "completed", "collector_owned_children_closed": False}
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_observed_frontend_screenshot_digest_matches_file(self):
        record = self.record()
        record["cleanup"] = {"status": "completed", "collector_owned_children_closed": True}
        record["frontends"]["windows_terminal"] = {
            "status": "observed", "ready_marker": {"status": "observed"},
            "synthetic_input": {"status": "observed"}, "cleanup": {"status": "completed"},
            "probe": {"status": "observed", "input": {"response_hex": "78"},
                      "cleanup": {"status": "completed"}},
            "screenshot": {"status": "observed", "file": "windows-terminal.png"},
        }
        with tempfile.TemporaryDirectory() as directory:
            screenshot = Path(directory) / "windows-terminal.png"
            screenshot.write_bytes(b"synthetic PNG fixture")
            record["frontends"]["windows_terminal"]["screenshot"]["sha256"] = hashlib.sha256(screenshot.read_bytes()).hexdigest()
            read.validate(record, directory)
            record["frontends"]["windows_terminal"]["screenshot"]["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                read.validate(record, directory)

    def test_conpty_success_requires_initial_and_resized_grid_and_restoration(self):
        record = self.record()
        host = {"status": "observed", "initial_cells": {"columns": 80, "rows": 24},
                "requested_cells": {"columns": 100, "rows": 32},
                "resize": {"status": "observed"}, "input": {"status": "observed"},
                "cleanup": {"status": "completed"},
                "output_redactions": {"osc8_numeric_ids": 0, "length_preserved": True}}
        child = {"status": "observed", "cleanup": {"status": "completed"},
                 "handles": {name: {"get_console_mode": False} for name in ("stdin", "stdout", "stderr")},
                 "console_device_handles": {name: {"get_console_mode": True} for name in ("CONIN$", "CONOUT$")},
                 "dimensions_before": {"window_columns": 80, "window_rows": 24},
                 "dimensions_after": {"window_columns": 100, "window_rows": 32},
                 "mode_restoration": {"exactly_restored": True, "input_before": 503, "input_after": 503,
                                      "output_before": 7, "output_after": 7},
                 "input": {"status": "observed", "response_hex": "78"}}
        record["cleanup"] = {"status": "completed", "collector_owned_children_closed": True}
        record["conpty"] = {"status": "observed", "host": host, "child": child}
        read.validate(record)
        host["initial_cells"] = {"columns": 79, "rows": 24}
        with self.assertRaises(ValueError):
            read.validate(record)


if __name__ == "__main__":
    unittest.main()
