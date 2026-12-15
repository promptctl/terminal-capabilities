"""Counterexamples to the M13.8 interpretation, without Windows or a live terminal."""
import hashlib
import json
from pathlib import Path
import unittest

from windows_read import frame, surface, read

ROOT = Path(__file__).resolve().parents[1]


def record(name):
    return json.loads((ROOT / (name + '.json')).read_bytes())


class Windows(unittest.TestCase):
    def test_failed_cleanup_is_preserved(self):
        failed = record("failed/E48a")
        self.assertTrue(failed["cleanup"]["unregistered"])
        self.assertEqual(read(failed)["pilot"]["incomplete"], "scratch cleanup")

    def test_collector_provenance(self):
        run = record("evidence/E48b")
        paths = {"frontend.ps1": ROOT / "foundations/windows", "remote.ps1": ROOT / "foundations/wsl"}
        for name, expected in run["digests"].items():
            path = paths.get(name, ROOT / "implementation/windows") / name
            source = path.read_bytes().replace(b"\r\n", b"\n")
            if path.suffix != ".py":
                source = source.replace(b"\n", b"\r\n")
            self.assertEqual(hashlib.sha256(source).hexdigest(), expected, name)

    def test_independent_spacing_and_valid_changed_effect(self):
        image = dict(size=[900, 600], focused=True, green=9000,
                     patches=[[20, 60, 80, 100], [740, 60, 800, 100], [20, 460, 80, 500]])
        self.assertEqual(surface(image), [80, 24])
        image["patches"][1] = [620, 60, 680, 100]
        self.assertEqual(surface(image), [68, 24])
        image["patches"][1][2] -= 12
        self.assertIsNone(surface(image))
        image["focused"] = False
        with self.assertRaisesRegex(ValueError, "uncontrolled surface"):
            surface(image)

    def test_writer_marker_requires_complete_frame(self):
        frame_bytes = (b"\x1b[0m\x1b[2J\x1b[H\x1b[48;2;0;255;0m"
                       b"\x1b[2;2H      \x1b[3;2H      \x1b[2;74H      \x1b[3;74H      "
                       b"\x1b[22;2H      \x1b[23;2H      \x1b[0m\x1b[H")
        writer = dict(grid=[80, 24], bytes=frame_bytes.hex(), sent=len(frame_bytes))
        self.assertEqual(frame(writer), [80, 24])
        with self.assertRaisesRegex(ValueError, "marker positions"):
            frame(dict(writer, grid=[81, 24]))
        with self.assertRaisesRegex(ValueError, "incomplete writer"):
            frame(dict(writer, sent=1))

    def test_pairing_and_independent_grids(self):
        result = read(record("evidence/E48b"))
        console = result.pop("console-native")
        self.assertEqual(console["incomplete"], "window")
        self.assertEqual(console["mapping"]["size"], [0, 0])
        self.assertEqual(console["servers"][0]["name"], "conhost.exe")
        self.assertEqual(len(result), 8)
        for name, visit in result.items():
            self.assertTrue(visit["resized"] and visit["key_received"], name)
            self.assertNotEqual(visit["samples"][0]["grid"], visit["samples"][1]["grid"])
            for sample in visit["samples"]:
                self.assertTrue(sample["controlled"])
                self.assertEqual(sample["grid"], sample["writer"])
                self.assertEqual(sample["grid"], sample["report"])
                self.assertEqual(sample["grid"], list(map(round, sample["pixels"])))

    def test_changed_reply_is_evidence_and_obscured_surface_is_not(self):
        run = record("evidence/E48b")
        row = next(r for r in run["cases"] if r["case"] == "conemu-wsl")
        row["child"]["samples"][0]["probes"]["size"]["response"] = "1b5b383b33303b393074"
        row["host"]["first"]["patches"].pop()
        sample = read(run)["conemu-wsl"]["samples"][0]
        self.assertEqual(sample["report"], [90, 30])
        self.assertIsNone(sample["pixels"])
        self.assertEqual(sample["writer"], [80, 25])

    def test_launch_and_mapping_controls(self):
        run = record("evidence/E48b")
        rows = {r["case"]: r for r in run["cases"]}
        rows["console-native"]["host"]["child_launched"] = False
        self.assertNotIn("mapping", read(run)["console-native"])
        rows["wezterm-native"]["host"]["child_launched"] = False
        with self.assertRaisesRegex(ValueError, "wrong child"):
            read(run)
        rows["wezterm-native"]["host"]["child_launched"] = True
        rows["vscode-wsl"]["child"]["remote_server_ancestor"] = False
        with self.assertRaisesRegex(ValueError, "unpaired editor"):
            read(run)

    def test_lost_key_and_stale_modes(self):
        run = record("evidence/E48b")
        rows = {r["case"]: r for r in run["cases"]}
        rows["vscode-native"]["child"]["key"] = ""
        rows["windows-terminal-wsl"]["child"]["after"]["iflag"] = 0
        result = read(run)
        self.assertEqual(result["vscode-native"]["incomplete"], "key control")
        self.assertEqual(result["windows-terminal-wsl"]["incomplete"], "cleanup")
