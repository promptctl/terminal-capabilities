import unittest
from nested_read import read, load


class Nested(unittest.TestCase):
    def test_reset_and_link(self):
        record = load('E148')
        self.assertTrue(all(read(record).values()))
        record['parser']['results'][0]['flags'][17] = []
        record['observer']['visits'][1]['cells'][22][5] = 'https://example.org'
        checks = read(record)
        self.assertFalse(checks['direct/installed/cells'])
        self.assertFalse(checks['tmux/installed/links'])

    def test_visual(self):
        data = load('E147')
        data['observer']['visits'][1]['pixels'] = data['observer']['visits'][0]['pixels']
        self.assertFalse(read(data, 'E147')['direct/probe/ink'])

    def test_control(self):
        data = load('E147')
        data['parser']['results'][0]['flags'][2] = ['bold']
        with self.assertRaisesRegex(ValueError, 'plain'):
            read(data, 'E147')

    def test_screen_input(self):
        data = load('E147')
        probe = data['rows'][-1]
        probe['emitted'] = probe['emitted'].replace('1b5b336d', '1b5b376d')
        with self.assertRaisesRegex(ValueError, 'request'):
            read(data, 'E147')

    def test_missing_reset(self):
        data = load('E148')
        data['rows'][-1]['plans'][4]['omitted'] = []
        self.assertFalse(read(data)['direct/missing/reason'])
