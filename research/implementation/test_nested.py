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
