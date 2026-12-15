"""Challenge the E23 reader with intact, incomplete and contrary controls."""
import copy
import unittest

import read


def probe(case="kitty-direct"):
    queries = {}
    for name, stimulus in read.EXPECTED_QUERIES.items():
        response = "1b5b313b3152" if name == "cursor_position" else ""
        status = "observed" if response else "silent"
        queries[name] = {"status": status, "stimulus_hex": stimulus,
                         "response_hex": response, "elapsed_ns": 1000}
    return {
        "evidence": "E23", "question": "Q13.1", "method": "M13.2",
        "schema": read.PROBE_SCHEMA, "case": case, "collector_sha256": "a" * 64,
        "source_versions": {"distro": {"id": "ubuntu", "version_id": "26.04"}},
        "host_markers_present": {"WT_SESSION": False, "TMUX": False},
        "fds": {str(fd): {"isatty": True, "tty_category": "pts",
                           "cells": {"rows": 24, "columns": 80}} for fd in range(3)},
        "queries": queries,
        "termios_before": {"icanon": True, "echo": True, "isig": True, "vmin": 1, "vtime": 0},
        "termios_after": {"icanon": True, "echo": True, "isig": True, "vmin": 1, "vtime": 0},
        "termios_restored": True,
        "cleanup": {"status": "completed"}, "child_exit": {"status": "completed"},
        "ordinary_input": {"status": "observed", "stimulus_hex": "78", "response_hex": "78"},
    }


def record():
    child = probe()
    vte_runs = []
    for enabled in (False, True):
        vte_runs.append({
            "allow_hyperlink_requested": enabled,
            "allow_hyperlink_readback": enabled,
            "link_target_at_cell": "https://example.org/vte-policy" if enabled else None,
            "link_query": {"status": "observed" if enabled else "silent",
                           "rows_sampled": 3, "columns_sampled": 8},
            "link_text_present": True,
            "mode": {"main_before_present": True, "alternate_present": True,
                     "main_restored_present": True, "alternate_absent_after_restore": True,
                     "main_before": {"pixel_counts": {"background_rgb_1b4d73": 100}},
                     "alternate": {"pixel_counts": {"foreground_rgb_fabe46": 100}},
                     "restored": {"pixel_counts": {"background_rgb_1b4d73": 100,
                                                     "foreground_rgb_fabe46": 0}}},
            "appearance": {"image": f"vte-{enabled}.png", "sha256": "c" * 64,
                            "pixel_counts": {"foreground_rgb_fabe46": 100}},
            "cleanup": {"status": "completed"}, "surface_file_valid": True,
        })
    return {
        "evidence": "E23", "question": "Q13.1", "method": "M13.2",
        "schema": read.EVIDENCE_SCHEMA, "utc": "2026-12-14T00:00:00+00:00",
        "source_versions": {"python": "3.10", "distro": {"id": "ubuntu"}},
        "collector_digests": {"run.sh": "b" * 64, "probe.py": "a" * 64},
        "recorder_sha256": "b" * 64,
        "runs": [{
            "case": "kitty-direct", "application": "kitty", "layer": "direct",
            "probe": child,
            "host_actions": {
                "title_matched": True,
                "ordinary_input": {"status": "injected"},
                "resize": {"status": "observed"},
                "screenshot": {"status": "captured", "dimensions": {
                    "pixel_counts": {"foreground_rgb_fabe46": 100}}},
            },
            "application_exit_status": 0, "tmux_cleanup": "not_applicable",
            "surface_file_valid": True,
        }],
        "vte_policy": {"schema": "promptctl-vte-policy/1", "vte_library_version": "0.78.2",
                       "single_changed_property": "allow_hyperlink",
                       "stimulus_target": "https://example.org/vte-policy", "runs": vte_runs},
    }


class ReaderTest(unittest.TestCase):
    def test_retained_replay_requires_every_declared_positive_case(self):
        record_value = record()
        summaries = read.check_record(record_value, verify_files=False)
        self.assertEqual(read.retained_replay_problems(record_value, summaries), [
            "no retained evidence contract for distro release None"])
        record_value["source_versions"]["distro"]["version_id"] = "24.04"
        self.assertEqual(read.retained_replay_problems(record_value, summaries), [
            "published positive case is missing: alacritty-direct",
            "published positive case is missing: gnome-terminal-direct",
        ])

    def test_intact_controls_allow_a_measured_silent_query(self):
        summary = read.check_record(record(), verify_files=False)[0]
        self.assertTrue(summary["positive_query_control"])
        self.assertFalse(summary["problems"])

    def test_missing_positive_control_makes_query_negatives_unusable(self):
        value = record()
        value["runs"][0]["probe"]["queries"]["cursor_position"]["response_hex"] = ""
        value["runs"][0]["probe"]["queries"]["cursor_position"]["status"] = "silent"
        summary = read.check_record(value, verify_files=False)[0]
        self.assertFalse(summary["positive_query_control"])
        self.assertTrue(any("query negatives unusable" in issue for issue in summary["problems"]))

    def test_contrary_unknown_query_response_is_valid_measurement(self):
        value = record()
        item = value["runs"][0]["probe"]["queries"]["unknown_private"]
        item["status"] = "observed"
        item["response_hex"] = "1b5d3939393b6f6b1b5c"
        summary = read.check_record(value, verify_files=False)[0]
        self.assertEqual(summary["unknown_private_status"], "observed")
        self.assertFalse(summary["problems"])

    def test_invalid_status_bytes_and_stimulus_are_rejected(self):
        value = record()
        query = value["runs"][0]["probe"]["queries"]["background_color"]
        query["status"] = "silent"
        query["response_hex"] = "78"
        query["stimulus_hex"] = "00"
        summary = read.check_record(value, verify_files=False)[0]
        self.assertTrue(any("stimulus mismatch" in issue for issue in summary["problems"]))
        self.assertTrue(any("says silent with bytes" in issue for issue in summary["problems"]))

    def test_restoration_and_host_input_are_independent_controls(self):
        value = record()
        value["runs"][0]["probe"]["termios_restored"] = False
        value["runs"][0]["host_actions"]["ordinary_input"]["status"] = "failed_setup"
        summary = read.check_record(value, verify_files=False)[0]
        self.assertTrue(any("termios restoration" in issue for issue in summary["problems"]))
        self.assertTrue(any("synthetic host input" in issue for issue in summary["problems"]))

    def test_vte_policy_pair_keeps_contrary_link_outcome_reviewable(self):
        policy = record()["vte_policy"]
        policy["runs"][0]["link_target_at_cell"] = "https://example.org/vte-policy"
        summary = read.check_vte_policy(policy)
        self.assertEqual(summary["link_targets_by_setting"], [
            "https://example.org/vte-policy", "https://example.org/vte-policy"])
        self.assertFalse(summary["problems"])

    def test_vte_mode_control_failure_cannot_support_the_policy_pair(self):
        policy = record()["vte_policy"]
        policy["runs"][1]["mode"]["alternate_present"] = False
        summary = read.check_vte_policy(policy)
        self.assertTrue(any("alternate-screen control failed" in issue
                            for issue in summary["problems"]))


if __name__ == "__main__":
    unittest.main()
