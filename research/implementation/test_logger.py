import json
import unittest
from logger_read import ROOT, read


def sample(key='E95d'):
    return json.loads((ROOT/'evidence'/f'{key}.json').read_bytes())


class LoggerComparison(unittest.TestCase):
    def test_replay(self):
        self.assertTrue(all(read(sample('E95'), True)))
        self.assertTrue(all(read(sample('E95b'), heading='Viewport checks')))
        self.assertTrue(all(read(sample('E95c'), heading='Shared environment checks')))
        self.assertEqual(read(sample()), [True]*19)

    def test_corrupted_machine_or_destination(self):
        data = sample()
        data['rows'][5]['pager']['output'] += '1b5b324a'
        data['grids'][3]['labels'][0][1][1] += '/wrong'
        machine = data['rows'][18]['sinks']['report']
        machine['utf8'] = machine['utf8'].replace('missing', 'MISSING')
        self.assertEqual([i for i, result in enumerate(read(data)) if not result], [1, 3, 16])

    def test_invalidate_failed_controls(self):
        data = sample()
        data['grids'][-1]['rows'] = ['stale']
        with self.assertRaisesRegex(ValueError, 'scrollback'):
            read(data)
        data = sample()
        data['rows'][3]['pager']['pending'] = 1
        with self.assertRaisesRegex(ValueError, 'pager restoration'):
            read(data)
        data = sample()
        human = data['rows'][1]['sinks']['human']
        human['utf8'] = human['utf8'].replace('^[', 'xx')
        with self.assertRaisesRegex(ValueError, 'calibration'):
            read(data)
