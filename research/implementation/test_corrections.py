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
        keys['refused']['stale']['rejected'] = False
        rows = read(sample)
        for name, checks in [('span', ('corrected', 'skipped')), ('text', ('history', 'private')),
                             ('keyboard', ('picker', 'rejected'))]:
            for check in checks:
                self.assertFalse(rows[name][check])

    def test_direct_and_related_can_agree_on_the_wrong_grant(self):
        sample = record()
        span, text, keys = [row['result'] for row in sample['rows']]
        span['before']['direct']['action']['encoding'] = 'underline.curly'
        span['skipped']['report']['discarded'] = [True]
        text['after']['report']['evidence'][-1]['disposition'] = 'applicable'
        keys['before']['direct']['reasons'][0]['evidence'] = [5]
        keys['before']['report']['related'][0]['reasons'][0]['evidence'] = [5]
        keys['after']['report']['evidence'].pop()
        keys['skipped']['report']['advice']['action']['encoding'] = 'input.line'
        rows = read(sample)
        self.assertFalse(rows['span']['initial'] or rows['span']['skipped'])
        self.assertFalse(rows['text']['corrected'])
        self.assertFalse(rows['keyboard']['initial'] or rows['keyboard']['corrected'] or rows['keyboard']['skipped'])

    def test_primary_evidence_and_picker_binding_have_independent_controls(self):
        sample = record()
        span, text, keys = [row['result'] for row in sample['rows']]
        span['after']['report']['scope']['generation'] = 0
        text['before']['report']['related'].append({'operation': 'glyph'})
        keys['after']['report']['advice']['reasons'][0]['evidence'] = [5]
        keys['after']['picker']['capability']['reasons'][0]['evidence'] = [5]
        keys['before']['picker']['binding'] = dict(kind='use', index=8, mode='inherited')
        rows = read(sample)
        self.assertFalse(rows['span']['corrected'] or rows['text']['initial'])
        self.assertFalse(rows['keyboard']['corrected'] or rows['keyboard']['picker'])

    def test_withdraw_on_changed_generation(self):
        sample = record()
        sample['rows'][1]['request']['target']['observations'][0]['scope']['generation'] = 2
        with self.assertRaisesRegex(ValueError, 'historical input'):
            read(sample)
