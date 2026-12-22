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
