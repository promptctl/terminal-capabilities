import unittest
from regions_read import read, load


class Region(unittest.TestCase):
    def test_history(self):
        record = load('E145')
        self.assertTrue(all(read(record).values()))
        record['result']['cases']['up']['server']['moved']['lines'].insert(1, 'A')
        self.assertFalse(read(record)['up/server/scroll'])

    def test_initial(self):
        record = load('E144')
        record['result']['initial']['wrap'] = False
        with self.assertRaisesRegex(ValueError, 'initial state'):
            read(record, 'E144')

    def test_edge_and_shell(self):
        record = load('E145')
        record['result']['cases']['down']['observed']['printable']['cursor'] = [16, 2]
        record['result']['cases']['interrupted']['server']['next']['lines'][3] = ''
        checks = read(record)
        self.assertFalse(checks['down/observed/printable'])
        self.assertFalse(checks['interrupted/server/next'])

    def test_recipe(self):
        record = load('E145')
        for target in ('direct', 'pane'):
            record['result']['cases']['up'][target]['action']['reset']['bottom'] = 5
        self.assertFalse(read(record)['up'])
        del record['descriptions']['xterm-256color']['dl1']
        with self.assertRaisesRegex(ValueError, 'declared controls'):
            read(record)
