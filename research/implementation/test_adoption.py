import unittest
from adoption_read import load, read


class Adoption(unittest.TestCase):
    def test_hidden_failure(self):
        trial = load('E151')
        self.assertTrue(all(read(trial).values()))
        case = trial['result']['cases']['host/stale']
        case['seen']['leave']['region'] = [0,5]
        self.assertFalse(read(trial)['host/stale/recovery'])

    def test_pair(self):
        trial = load('E151')
        trial['result']['cases']['host/stale']['calibration']['cursor'] = [4,0]
        with self.assertRaisesRegex(ValueError,'calibration'):
            read(trial)

    def test_observer_controls(self):
        for stage, field, value in [
            ('seed','bytes',''),
            ('seed','reply','report'),
            ('calibration','painted',False),
            ('calibration','lines',['other']*6),
            ('next','bytes','\x1b[3;1HNEXT'),
            ('next','ms',1),
        ]:
            with self.subTest(stage=stage, field=field):
                trial = load('E151')
                trial['result']['cases']['host/stale'][stage][field] = value
                with self.assertRaises(ValueError):
                    read(trial)

    def test_intervals_fit_inside_trial(self):
        for clock in ('hostNs','paintNs'):
            with self.subTest(clock=clock):
                trial = load('E151')
                trial['result']['cases']['host/direct'][clock] = trial['elapsed_ns']
                with self.assertRaisesRegex(ValueError,'trial duration'):
                    read(trial)

    def test_omission(self):
        trial = load('E151')
        trial['result']['cases']['host/withheld']['inputs']['samples'] = []
        with self.assertRaisesRegex(ValueError,'inputs'):
            read(trial)

    def test_extent_and_placement(self):
        trial = load('E151')
        cases = trial['result']['cases']
        cases['ordinary/direct']['label']['cells'][5][2] = 'https://a'
        cases['host/direct']['seen']['paint']['lines'][1] = 'lost'
        checks = read(trial)
        self.assertFalse(checks['ordinary/direct/cells'])
        self.assertFalse(checks['host/direct/rows'])
