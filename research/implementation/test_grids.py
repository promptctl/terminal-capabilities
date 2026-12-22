import unittest
from grids_read import load, read


class Grids(unittest.TestCase):
    def test_stale_writer_and_missing_control(self):
        record = load('E128')
        self.assertTrue(all(read(record).values()))
        record['runs'][0]['result']['grids'][1]['columns'] = 64
        self.assertFalse(read(record)['tty/widget'])
        record = load('E128')
        record['runs'][1]['unchanged'] = False
        with self.assertRaisesRegex(ValueError, 'cleanup'):
            read(record)
