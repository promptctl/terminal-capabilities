"""Counterexamples for changed advances and withdrawn controls in E56b."""
import copy
import json
from pathlib import Path
import unittest

from width_read import read

ROOT = Path(__file__).parents[1]


class WidthReaderTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / 'evidence/E56b.json').read_bytes())

    def test_changed_valid_advance_changes_interpretation(self):
        changed = copy.deepcopy(self.record)
        row = next(row for row in changed['samples'] if row['name'] == 'wide' and row['column'] == 1)
        row['reply_hex'] = '1b5b353b3352'
        row['cursor'] = [2, 4]
        result = read(changed)
        self.assertEqual(result['samples']['wide@1']['after_text'], [3, 5])

    def test_broken_initial_control_withdraws_measurement(self):
        changed = copy.deepcopy(self.record)
        changed['control_initial']['reply_hex'] = '1b5b313b3152'
        with self.assertRaisesRegex(ValueError, 'cursor position control failed'):
            read(changed)


if __name__ == '__main__':
    unittest.main()
