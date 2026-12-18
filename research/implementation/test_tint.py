from unittest import TestCase
from tint_read import read, load


class LineColour(TestCase):
    def setUp(self):
        self.raw, self.trial = load('E102'), load('E103c')

    def test_a_changed_effect_challenges_the_prediction(self):
        self.assertTrue(all(read(self.raw, self.trial).values()))
        self.raw['observer']['visits'][5]['cells'][7][2] = 6
        self.assertFalse(read(self.raw, self.trial)['direct/single/24/cells'])

    def test_unchanged_text_wrong_colour(self):
        self.trial['observer']['visits'][2]['pixels'] = self.trial['observer']['visits'][0]['pixels']
        self.assertFalse(read(self.raw, self.trial)['tmux/single/installed'])

    def test_changed_input_or_missing_baseline(self):
        self.raw['rows'][4]['change'] = '24'
        with self.assertRaisesRegex(ValueError, 'stimulus'):
            read(self.raw, self.trial)
        self.raw = load('E102')
        self.raw['observer']['visits'][0]['cells'][3][0] = 1
        with self.assertRaisesRegex(ValueError, 'plain control'):
            read(self.raw, self.trial)

    def test_black_line_hidden_on_black_background(self):
        visits = self.raw['observer']['visits']
        visits[37]['cells'][7][2] = 6
        self.assertFalse(read(self.raw, self.trial)['styled/curly/24'])
