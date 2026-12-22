import unittest
from live_layout_read import load, read


class LiveLayout(unittest.TestCase):
    def test_independent_outcomes(self):
        record = load('E134')
        self.assertTrue(all(read(record).values()))
        record['widget']['second']['copied'] = 'K'
        record['widget']['overflow']['handled'] = False
        record['terminal']['accepted'] = True
        record['wire'][0] += '20'
        checks = read(record)
        self.assertEqual({key for key in checks if not checks[key]}, {'overflow/copy', 'second/copy', 'pty/retired', 'first/wire'})

    def test_controls(self):
        record = load('E135')
        record['system'] = 'Linux'
        with self.assertRaisesRegex(ValueError, 'host'):
            read(record)
        record = load('E134')
        record['widget']['overflow']['next'] = ''
        with self.assertRaisesRegex(ValueError, 'overflow control'):
            read(record)
        record = load('E134')
        record['sizes'][0][1] = 14
        with self.assertRaisesRegex(ValueError, 'PTY controls'):
            read(record)
