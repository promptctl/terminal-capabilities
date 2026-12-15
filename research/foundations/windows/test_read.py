import contextlib
import io
import unittest

import read


class WindowsReaderTests(unittest.TestCase):
    def record(self):
        return {
            "evidence": "E24", "question": "Q13.1",
            "schema": "promptctl-windows-evidence/1", "utc": "2026-01-01T00:00:00Z",
            "source_versions": {"windows": {"build": "26100"}, "runner_image": {"image_os": "windows-2025", "image_version": "test"}, "powershell": "7"},
            "runner_handles": {name: {"get_console_mode": False} for name in ("stdin", "stdout", "stderr")},
            "direct_console": {"status": "failed_setup", "launch": {"status": "failed_setup"}, "child": None},
            "redirected_pipes": {"status": "observed", "stdout_hex": "43385f5354444f5554", "stderr_hex": "43385f535444455252", "exit_code": 0, "child": {"console_redirected": {"stdin": True, "stdout": True, "stderr": True}, "synthetic_input_hex": "78", "exit_status": "observed"}},
            "conpty": {"status": "failed_setup", "host": {"status": "invalid_control", "resize": {"status": "not_attempted"}, "input": {"status": "not_attempted"}, "cleanup": {"status": "completed"}}},
            "frontends": {"windows_terminal": {"status": "not_attempted"}},
            "cleanup": {"status": "completed"},
        }

    def test_renders_failed_setup_and_pipe_control_separately(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(self.record())
        text = output.getvalue()
        self.assertIn("new Console Host launch=failed_setup", text)
        self.assertIn("redirected-pipe control=observed", text)
        self.assertIn("synthetic ConPTY host=invalid_control", text)
        self.assertIn("windows_terminal:not_attempted", text)

    def test_rejects_other_schema(self):
        record = self.record()
        record["schema"] = "future"
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_missing_positive_console_key_marker(self):
        record = self.record()
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": ""}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_observed_console_with_invalid_cleanup(self):
        record = self.record()
        record["direct_console"] = {
            "status": "observed", "launch": {"status": "observed"},
            "child": {"status": "observed", "cleanup": {"status": "failed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)

    def test_rejects_passing_console_mislabeled_failed_setup(self):
        record = self.record()
        record["direct_console"] = {
            "status": "failed_setup", "launch": {"status": "observed"},
            "child": {"status": "observed", "cleanup": {"status": "completed"},
                      "mode_restoration": {"exactly_restored": True},
                      "input_events": {"status": "observed", "response_hex": "78"}},
        }
        with self.assertRaises(ValueError):
            read.validate(record)


if __name__ == "__main__":
    unittest.main()
