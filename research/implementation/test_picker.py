import unittest
from picker_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E155b')).values()))

    def test_wrong_selection(self):
        record = load('E155b')
        record['cases']['raw']['trials'][0]['result_pipe'] = ''
        self.assertFalse(read(record)['acceptFalse'])

    def test_editor(self):
        record = load('E155b')
        record['cases']['edits'][0]['value'] = '4241'
        self.assertFalse(read(record)['editor/cancelFalse'])

    def test_lost_focus(self):
        record = load('E155b')
        record['cases']['focus'][0]['events'].pop(0)
        self.assertFalse(read(record)['forwarded'])

    def test_successor(self):
        record = load('E155b')
        next(r for r in record['cases']['raw']['trials'] if r['case']=='restore')['next']['data'] = 'garbage'
        self.assertFalse(read(record)['restoreFalse'])

    def test_missing_editor_write(self):
        record = load('E155b')
        next(e for e in record['cases']['edits'][0]['events'] if e[1]=='sent')[2] = ''
        with self.assertRaisesRegex(ValueError,'editor writes'):
            read(record)
