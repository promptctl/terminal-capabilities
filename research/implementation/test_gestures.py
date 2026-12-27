import unittest
from gestures_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E156b')).values()))

    def test_missed_target(self):
        record = load('E156b')
        record['result']['cases']['comparisons'][0]['after']['accepted'] = 'alpha'
        self.assertFalse(all(read(record).values()))

    def test_leaked_click(self):
        record = load('E156b')
        row = record['result']['cases']['transitions'][0]
        row['next'] = row['active']
        self.assertFalse(read(record)['owned'])
