import unittest
from frame_window_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E154b')).values()))

    def test_paint(self):
        record = load('E154b')
        record['result']['cases']['marked'][0] = 0
        self.assertFalse(read(record)['first'])

    def test_interrupt(self):
        record = load('E154b')
        rows = record['result']['cases']['routes']
        next(r for r in rows if r['path']=='direct' and r['interrupted'])['actions'].pop()
        self.assertFalse(read(record)['direct1'])
