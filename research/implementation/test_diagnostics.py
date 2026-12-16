import json
from pathlib import Path
import unittest

from diagnostics_read import read


def record(key='E82b'):
    return json.loads((Path(__file__).resolve().parents[1]/f'evidence/{key}.json').read_bytes())


class Diagnostics(unittest.TestCase):
    def test_outcomes(self):
        rows = read(record())
        self.assertEqual(rows, read(record('E82')))
        self.assertEqual(len(rows), 6)
        for result in rows.values():
            self.assertEqual(result, dict(report=True, human=True, decision=True))

    def test_different_outcomes_with_controls_intact(self):
        sample = record()
        terminal, pager, alias = sample['trials'][:3]
        sink = terminal['sinks']['report']
        sink['utf8'] = '!' + sink['utf8'][1:]
        pager['received'] *= 2
        alias['action']['index'] = 1
        rows = read(sample)
        self.assertFalse(rows['terminal']['report'])
        self.assertFalse(rows['pager']['human'])
        self.assertFalse(rows['alias']['decision'])

    def test_incomplete_run(self):
        sample = record()
        sample['trials'][2]['sinks']['report']['eof'] = False
        with self.assertRaisesRegex(ValueError, 'Truncated sink'):
            read(sample)

    def test_false_control_and_wrong_json_type(self):
        sample = record()
        sample['trials'][0]['action']['index'] = True
        self.assertFalse(read(sample)['terminal']['decision'])
        sample['trials'][1]['sinks']['report']['reads'] = [[0, 25], [1, -1]]
        with self.assertRaisesRegex(ValueError, 'Unordered reads'):
            read(sample)
        sample['sha256'] = ''
        with self.assertRaisesRegex(ValueError, 'provenance'):
            read(sample)
