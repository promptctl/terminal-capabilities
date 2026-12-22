import unittest
from frames_read import read, load


class Frame(unittest.TestCase):
    def test_interrupted(self):
        record = load('E149')
        self.assertTrue(all(read(record).values()))
        rows = record['result']['cases']
        rows['plain']['first']['paint']['lines'][1] = 'lost'
        rows['resize']['first']['painted'] = True
        rows['interrupted']['shell']['next']['cursor'] = [4,1]
        checks = read(record)
        for key in ['plain/paint','resize/cancel','shell/recover']:
            self.assertFalse(checks[key])

    def test_invalid_control(self):
        record = load('E149')
        record['result']['cases']['resize']['initial']['lines'][0] = ''
        with self.assertRaisesRegex(ValueError, 'initial state'):
            read(record)

    def test_neighbour_and_background(self):
        record = load('E149')
        case = record['result']['cases']['resize']
        case['after'][0] = 0
        case['fresh']['label']['cells'][5][4] = 'https://a'
        checks = read(record)
        self.assertFalse(checks['theme'])
        self.assertFalse(checks['fresh/links'])
