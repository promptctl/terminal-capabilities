import unittest
from input_loop_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E153')).values()))

    def test_duplicate(self):
        record = load('E153')
        record['cases']['successor'] *= 2
        self.assertFalse(read(record)['successor'])

    def test_missed_reply(self):
        record = load('E153')
        record['cases']['applied'] = False
        self.assertFalse(read(record)['survivor'])
