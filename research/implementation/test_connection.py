import unittest
from connection_read import load, read


class Replay(unittest.TestCase):
    def test_record(self):
        self.assertTrue(all(read(load('E157b')).values()))

    def test_outcomes(self):
        for key,path,replacement in [
            ('input', ['node','app','keys'], []),
            ('scope', ['embedded','updates'], []),
            ('data', ['node','data'], 'READY{"selected":"bravo"}\n'),
            ('replacement', ['node','app','applied'], True),
            ('redraw', ['embedded','frames',1,'wire',0,'region'], [1,4]),
            ('successor', ['after','next'], '\x1b[200~NEXT\x1b[201~\r')]:
            with self.subTest(key=key):
                record = load('E157b')
                item = record['result']['cases']
                for part in path[:-1]:
                    item = item[part]
                item[path[-1]] = replacement
                self.assertFalse(read(record)[key])

    def test_setup(self):
        record = load('E157b')
        record['result']['cases']['node']['foreground'] = False
        with self.assertRaisesRegex(ValueError, 'launch'):
            read(record)
