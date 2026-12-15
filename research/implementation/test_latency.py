"""Counterexamples for changed outcomes, measured delays and broken controls."""
import copy
import json
from pathlib import Path
import unittest

from latency_read import read

ROOT = Path(__file__).parents[1]


class LatencyReaderTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / 'evidence/E52.json').read_bytes())

    def test_changed_valid_reply_delay_changes_distribution(self):
        changed = copy.deepcopy(self.record)
        rows = [row for row in changed['trials'] if row['condition'] == 'near-deadline']
        for row in rows:
            release = next(event for event in row['events'] if event['event'] == 'response-released')
            index = row['events'].index(release)
            for event in row['events'][index:]:
                event['at'] += 10
            row['completedAt'] += 10
            row['elapsedMs'] += 10
            for outcome in row['outcomes']:
                outcome['timing']['receivedAt'] += 10
        before = read(self.record)['cohorts']['near-deadline/single']['reply_flight_p50_ms']
        after = read(changed)['cohorts']['near-deadline/single']['reply_flight_p50_ms']
        self.assertEqual(after - before, 10)

    def test_broken_cleanup_control_withdraws_record(self):
        changed = copy.deepcopy(self.record)
        changed['trials'][0]['cleanup']['deadlineTimers'] = 1
        with self.assertRaisesRegex(ValueError, 'host cleanup control failed'):
            read(changed)

    def test_reply_without_its_observed_release_is_rejected(self):
        changed = copy.deepcopy(self.record)
        row = next(row for row in changed['trials'] if row['condition'] == 'prompt')
        release = next(event for event in row['events'] if event['event'] == 'response-released')
        row['events'].remove(release)
        with self.assertRaisesRegex(ValueError, 'reply outcome has no released response'):
            read(changed)

    def test_measured_near_and_forced_late_outcomes_stay_distinct(self):
        summary = read(self.record)['cohorts']
        self.assertEqual(summary['near-deadline/single']['outcomes'], {'reply': 10})
        self.assertEqual(summary['after-deadline/single']['outcomes'], {'timeout': 10})
        self.assertEqual(summary['after-deadline/single']['late_responses'], 10)
        self.assertEqual(summary['after-deadline/single']['successor_control_passes'], 10)


if __name__ == '__main__':
    unittest.main()
