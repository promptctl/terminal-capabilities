import unittest
from bindings_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E152b')).values()))

    def test_phase(self):
        record = load('E152b')
        record['cases']['direct/kitty_events']['release'] = ['skip','unmeasured',[]]
        self.assertFalse(read(record)['direct/kitty_events/release'])

    def test_control(self):
        record = load('E152b')
        record['cases']['tmux/legacy']['control'] = None
        with self.assertRaisesRegex(ValueError, 'plain control'):
            read(record)
