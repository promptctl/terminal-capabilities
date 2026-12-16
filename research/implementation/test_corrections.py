import json
from pathlib import Path
import unittest

from corrections_read import read


def record():
    return json.loads((Path(__file__).resolve().parents[1]/'evidence/E84.json').read_bytes())


class CorrectionStudy(unittest.TestCase):
    def test_installed_corrections(self):
        for case, checks in read(record()).items():
            self.assertTrue(all(checks.values()), (case, checks))

    def test_correct_action_with_wrong_evidence(self):
        sample = record()
        span, text, keys = [row['result'] for row in sample['rows']]
        span['after']['report']['discarded'].append(1)
        span['skipped']['refused'] = False
        text['after']['report']['corrections'] = []
        text['before']['report']['scope']['target'] = 'private-writer'
        keys['after']['picker']['kind'] = 'line'
        keys['refused'][1] = False
        rows = read(sample)
        for name, checks in [('span', ('corrected', 'skipped')), ('text', ('history', 'private')),
                             ('keyboard', ('picker', 'rejected'))]:
            for check in checks:
                self.assertFalse(rows[name][check])

    def test_withdraw_on_changed_generation(self):
        sample = record()
        sample['rows'][1]['request']['target']['observations'][0]['scope']['generation'] = 2
        with self.assertRaisesRegex(ValueError, 'historical input'):
            read(sample)
