import unittest
from calibration_read import observed, load, read


class Calibration(unittest.TestCase):
    def test_launch_and_position_controls(self):
        with self.assertRaisesRegex(ValueError, 'position control|calibration'):
            observed(load('E130'))
        record = load('E130b')
        record['runs']['tmux']['child']['restored'] = False
        with self.assertRaisesRegex(ValueError, 'cleanup'):
            observed(record)

    def test_prediction(self):
        record = load('E131')
        self.assertTrue(all(read(record).values()))
        record['cases']['direct']['predictions'][0]['cells'] = 2
        self.assertFalse(read(record)['direct/ä/1/model'])

    def test_changed_grid_or_incomplete_receipt(self):
        live = load('E132')
        live['runs']['direct']['child']['resize'] = [[100, 30]]
        with self.assertRaisesRegex(ValueError, 'changed grid'):
            observed(live)
        packed = load('E133')
        packed['cases']['direct']['providers'][0]['version'] = 'earlier'
        packed['cases']['tmux']['font'] = None
        packed['cases']['tmux']['predictions'][0]['cells'] = True
        checks = read(packed)
        self.assertFalse(checks['direct/model'])
        self.assertFalse(checks['tmux/scope'])
        self.assertFalse(checks['tmux/ä/1/model'])
