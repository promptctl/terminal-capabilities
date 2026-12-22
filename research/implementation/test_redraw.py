import unittest
from redraw_read import read, load


class Recovery(unittest.TestCase):
    def test_interruption(self):
        record = load('E140')
        self.assertTrue(all(read(record).values()))
        record['result']['cases']['hiddenCancel']['final']['cursor'][0] += 1
        self.assertFalse(read(record)['hiddenCancel/restore'])

    def test_history_control(self):
        record = load('E140')
        record['result']['cases']['normal']['initial']['lines'][0] = ''
        with self.assertRaisesRegex(ValueError, 'initial state'):
            read(record)
