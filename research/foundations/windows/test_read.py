"""Challenge the measurements that give E24 its interpretation."""
import contextlib
import io
from pathlib import Path
import unittest

import read

HERE = Path(__file__).resolve().parent


class WindowsReaderTests(unittest.TestCase):
    def setUp(self):
        self.record = read.load(HERE / "E24.json")
        self.console = self.record["direct_console"]
        self.child = self.console["child"]
        self.bridge = self.record["conpty"]

    def test_renders_failed_setup_and_pipe_control_separately(self):
        self.record["direct_console"] = {"status": "failed_setup", "launch": {"status": "failed_setup"}}
        self.record["frontends"]["console_host"] = {"status": "not_observed", "window": None}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            read.render(self.record, HERE)
        self.assertIn("new console launch=failed_setup", output.getvalue())
        self.assertIn("redirected-pipe control=observed", output.getvalue())
        self.assertIn("synthetic ConPTY host=observed", output.getvalue())

    def test_rejects_other_schema(self):
        self.record["schema"] = "future"
        with self.assertRaisesRegex(ValueError, "schema"):
            read.validate(self.record)

    def test_rejects_missing_positive_console_key_marker(self):
        self.child["input_events"]["response_hex"] = ""
        with self.assertRaisesRegex(ValueError, "new-console"):
            read.validate(self.record)

    def test_rejects_observed_console_without_handle_measurements(self):
        del self.child["handles"]["stderr"]
        with self.assertRaisesRegex(ValueError, "new-console"):
            read.validate(self.record)

    def test_rejects_observed_console_with_invalid_cleanup(self):
        self.child["cleanup"]["status"] = "failed"
        with self.assertRaisesRegex(ValueError, "new-console"):
            read.validate(self.record)

    def test_rejects_passing_console_mislabeled_failed_setup(self):
        self.console["status"] = "failed_setup"
        with self.assertRaisesRegex(ValueError, "controls pass"):
            read.validate(self.record)

    def test_observed_console_requires_process_exit_despite_summary(self):
        del self.console["launch"]["exit_code"]
        with self.assertRaisesRegex(ValueError, "direct_console lacks verified"):
            read.validate(self.record)

    def test_observed_frontend_screenshot_digest_matches_file(self):
        read.validate(self.record, HERE)
        self.record["frontends"]["windows_terminal"]["screenshot"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "screenshot digest"):
            read.validate(self.record, HERE)

    def test_conpty_requires_initial_and_resized_grid(self):
        for when, key in (("initial_cells", "columns"), ("requested_cells", "rows")):
            with self.subTest(when=when):
                cells = self.bridge["host"][when]
                cells[key] -= 1
                with self.assertRaisesRegex(ValueError, "ConPTY observed"):
                    read.validate(self.record)
                cells[key] += 1

    def test_conpty_modes_must_be_measured_before_and_after(self):
        modes = self.bridge["child"]["mode_restoration"]
        del modes["input_before"], modes["input_after"]
        with self.assertRaisesRegex(ValueError, "ConPTY observed"):
            read.validate(self.record)

    def test_changed_handle_observation_remains_reportable(self):
        self.bridge["child"]["handles"]["stdout"].update(get_console_mode=True, mode_flags=7, error_code=None)
        read.validate(self.record)

    def test_frontend_input_does_not_excuse_missing_mode_readback(self):
        del self.record["frontends"]["vscode"]["probe"]["mode_restoration"]
        with self.assertRaisesRegex(ValueError, "vscode lacks verified"):
            read.validate(self.record)

    def test_pipe_requires_separate_api_measurements(self):
        del self.record["redirected_pipes"]["child"]["console_api_handles"]["stdout"]
        with self.assertRaisesRegex(ValueError, "pipe control"):
            read.validate(self.record)
