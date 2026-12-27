import unittest
from picker_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E155')).values()))

    def test_wrong_selection(self):
        record = load('E155')
        record['cases']['raw']['trials'][0]['result_pipe'] = ''
        self.assertFalse(read(record)['acceptFalse'])

    def test_editor(self):
        record = load('E155')
        record['cases']['edits'][0]['value'] = '4241'
        self.assertFalse(read(record)['editor/cancelFalse'])

    def test_lost_focus(self):
        record = load('E155')
        record['cases']['focus'][0]['events'].pop(0)
        self.assertFalse(read(record)['forwarded'])
