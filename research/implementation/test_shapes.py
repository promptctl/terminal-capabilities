from unittest import TestCase
from shapes_read import load, read


class Shapes(TestCase):
    def setUp(self):
        self.raw, self.trial = load('E100'), load('E101b')

    def test_moved_shape_and_inverse(self):
        self.assertTrue(all(read(self.raw, self.trial).values()))
        self.trial['observer']['visits'][2]['cells'][6][0] = 1
        self.raw['observer']['visits'][11]['cells'][-1][1] = False
        outcome = read(self.raw, self.trial)
        self.assertEqual([k for k,v in outcome.items() if not v], ['screen/requested/independent', 'screen/raw', 'styled/installed'])

    def test_unchanged_grid_different_paint(self):
        visits = self.trial['observer']['visits']
        visits[1]['pixels'] = visits[0]['pixels']
        self.assertFalse(read(self.raw, self.trial)['tmux/installed'])

    def test_bad_control_with_apparent_success(self):
        self.raw['rows'][5]['writer']['after'] = None
        with self.assertRaisesRegex(ValueError, 'changed path'):
            read(self.raw, self.trial)

    def test_missing_neighbour(self):
        self.trial['observer']['visits'][0]['cells'].pop()
        with self.assertRaisesRegex(ValueError, 'grid'):
            read(self.raw, self.trial)
