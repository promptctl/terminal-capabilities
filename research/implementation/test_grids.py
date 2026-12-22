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

    def test_different_node_build(self):
        record = load('E128')
        record['archive'] = '6638a4ce12ff0f4e34da2203387979de6bf37bc9d76651e5f9e23a2c400a884c'
        with self.assertRaisesRegex(ValueError, 'receipt'):
            read(record)

    def test_scope_and_released_result(self):
        record = load('E129')
        self.assertTrue(all(read(record).values()))
        record['runs'][0]['result']['grids'][1]['cells']['source'] = 'writer'
        self.assertFalse(read(record)['tty/widget'])
        record['system'] = 'Linux'
        with self.assertRaisesRegex(ValueError, 'platform'):
            read(record)
