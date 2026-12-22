import unittest
from glyphs_read import load, read, observe


class Glyphs(unittest.TestCase):
    def test_visual_and_logical_outcomes(self):
        record = load('E137')
        self.assertTrue(all(read(record).values()))
        record['cases']['first']['mixed']['copy'] = 'unsupported'
        record['cases']['second']['visual']['bidi'] = 'supported'
        record['cases']['unseen']['joined']['shaping'] = 'supported'
        self.assertEqual({k for k, ok in read(record).items() if not ok},
                         {'first/mixed', 'second/visual', 'unseen/joined'})

    def test_wrong_build(self):
        record = load('E139')
        record['sha256'] = load('E137')['sha256']
        with self.assertRaisesRegex(ValueError, 'archive for E139'):
            read(record, 'E139')

    def test_controls_and_third_raster(self):
        data = load('E136')
        first, second = list(observe(data))
        self.assertEqual(first, dict(joined=True, separate=False, order='AבאZ'))
        self.assertEqual(second, dict(joined=False, separate=False, order='AאבZ'))
        data['faces'][1]['mounted'] = 'Menlo'
        with self.assertRaisesRegex(ValueError, 'mounted font'):
            list(observe(data))
        data = load('E136')
        data['faces'][0]['selections']['control']['handled'] = False
        with self.assertRaisesRegex(ValueError, 'widget controls'):
            list(observe(data))
