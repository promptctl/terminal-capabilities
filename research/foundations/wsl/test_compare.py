"""A changed reply is a finding. Changed controls invalidate a desktop pair."""
from hashlib import sha256
from pathlib import Path
import unittest

import compare

HERE = Path(__file__).resolve().parent


class PairedReplies(unittest.TestCase):
    def setUp(self):
        self.windows = compare.native.load(HERE.parent / "windows" / "E24.json")
        self.wsl = compare.guest.load(HERE / "E25.json")
        self.terminal = self.wsl["frontend_attempts"]["windows_terminal"]["probe"]

    def test_hosted_record_bytes(self):
        # PowerShell emitted CRLF within each JSON document and appended one LF.
        originals = {
            "windows/E24.json": "353fcf7db9f4617e73edf20d0b60be208fa83fbe94c1533f403b279f88c8045d",
            "wsl/E25.json": "91196519c2727262e5a6fe35aba4cadbbcbab0b793748b3af26d096b799ba1c6",
        }
        for relative, digest in originals.items():
            data = (HERE.parent / relative).read_bytes()
            raw = data.removesuffix(b"\n").replace(b"\n", b"\r\n") + b"\n"
            self.assertEqual(sha256(raw).hexdigest(), digest, relative)

    def test_hosted_instruments(self):
        actual = {}
        for relative in ("windows/capture.ps1", "windows/frontend.ps1", "windows/native_host.cs",
                         "windows/native_child.cs", "wsl/remote.ps1", "linux/probe.py"):
            path = HERE.parent / relative
            source = path.read_bytes().replace(b"\r\n", b"\n")
            if path.suffix == ".py":
                key = "linux_probe_py"
            else:
                key = path.name.replace(".", "_")
                source = source.replace(b"\n", b"\r\n")
            actual[key] = sha256(source).hexdigest()
        self.assertEqual(self.windows["collector_digests"], actual)
        self.assertEqual(self.wsl["collector_digests"], actual)

    def test_console_window_mapping_changed_across_launches(self):
        prior = compare.native.load(HERE.parent / "windows" / "earlier-console.json")
        self.assertEqual(prior["source_versions"], self.windows["source_versions"])
        for record, executable in ((prior, "OpenConsole.exe"), (self.windows, "windows-native-child.exe")):
            case = record["direct_console"]
            self.assertEqual(case["launch"]["exit_code"], 0)
            self.assertEqual(case["launch"]["cleanup"], "completed")
            self.assertEqual(case["child"]["input_events"]["response_hex"], "78")
            self.assertTrue(case["child"]["mode_restoration"]["exactly_restored"])
            window = case["child"]["window"]
            self.assertEqual(window["serving_process"], executable)
            self.assertEqual((window["pixel_width"], window["pixel_height"]), (0, 0))

    def test_matched_observations(self):
        for name, rows in (("windows_terminal", 24), ("conemu", 25)):
            size, first, second = compare.compare(self.windows, self.wsl, name)
            self.assertEqual(size, (80, rows))
            self.assertEqual(first, second)
            self.assertEqual(bool(first["background_color"]), name == "windows_terminal")

    def test_changed_colour_response_under_same_controls(self):
        row = self.terminal["queries"]["background_color"]
        row.update(status="silent", response_hex="")
        output = list(compare.paired_rows(self.windows, self.wsl))
        self.assertTrue(any("background_color" in line and "different" in line for line in output))

    def test_no_cursor_control(self):
        self.terminal["queries"]["cursor_position"].update(status="silent", response_hex="")
        with self.assertRaisesRegex(ValueError, "cursor"):
            list(compare.paired_rows(self.windows, self.wsl))

    def test_host_resize_frame_is_a_separate_observation(self):
        host = self.wsl["host_harness"]["result"]
        raw = bytes.fromhex(host["output_hex"])
        self.assertIn(b"\x1b[8;32;100t", raw)
        host["output_hex"] = raw.replace(b"\x1b[8;32;100t", b"\x1b[8;24;080t").hex()
        rows = list(compare.bridge_rows(self.windows, self.wsl))
        self.assertIn("outer resize frame=True", rows[0])
        self.assertIn("outer resize frame=False", rows[1])
        self.assertIn("after=unclassified", rows[1])

    def test_incomplete_output_or_forced_exit_breaks_the_comparison(self):
        host = self.windows["conpty"]["host"]
        host["output_bytes"] += 1
        with self.assertRaisesRegex(ValueError, "incomplete"):
            list(compare.bridge_rows(self.windows, self.wsl))
        host["output_bytes"] -= 1
        host["cleanup"]["owned_child_terminated"] = True
        with self.assertRaisesRegex(ValueError, "exit failed"):
            list(compare.bridge_rows(self.windows, self.wsl))

    def test_wrong_query_stimulus(self):
        self.terminal["queries"]["background_color"]["stimulus_hex"] = "00"
        with self.assertRaisesRegex(ValueError, "query changed"):
            list(compare.paired_rows(self.windows, self.wsl))

    def test_grid_or_release_change_breaks_the_pair(self):
        self.terminal["controlling_tty_cells_after"]["rows"] += 1
        with self.assertRaisesRegex(ValueError, "grids"):
            list(compare.paired_rows(self.windows, self.wsl))
        self.wsl["frontend_packages"]["windows-terminal"]["package_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "release"):
            list(compare.paired_rows(self.windows, self.wsl))
