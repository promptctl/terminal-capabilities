from unittest import TestCase
import json
from session_records import load, ROOT
from theme_read import read


class Theme(TestCase):
    def setUp(self):
        self.steps = json.loads((ROOT/'foundations/colour/E36.json').read_bytes())
        self.cases = load('E113')['cases']

    def failures(self):
        checks = read(self.steps, load('E60'), load('E111'), self.cases)
        return [k for k,v in checks.items() if not v]

    def test_stale_redraw(self):
        self.assertEqual(self.failures(), [])
        self.cases[2]['frames'].append([1,'dark'])
        self.assertEqual(self.failures(), ['theme/False/redraw'])

    def test_reversal_ignored(self):
        self.cases[0]['references'][1]['variant'] = 'dark'
        self.assertEqual(self.failures(), ['current/True/reference'])

    def test_opposite_target_then_bad_reference(self):
        patches = self.steps['runs']['direct']['child']['steps'][1]['screen']['patches']
        patches[0] = patches[1]
        self.assertEqual(self.failures(), ['direct/patch/1'])
        patches[2] = patches[1]
        with self.assertRaisesRegex(ValueError, 'patch controls'):
            self.failures()
