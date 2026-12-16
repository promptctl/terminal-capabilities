import json
from pathlib import Path
import unittest

from input_read import read


def record():
    return json.loads((Path(__file__).resolve().parents[1]/'evidence/E83.json').read_bytes())


class InputStudy(unittest.TestCase):
    def test_all_readers(self):
        rows = read(record())
        self.assertEqual(len(rows), 8)
        for result in rows.values():
            self.assertTrue(all(result.values()), result)

    def test_disagrees_even_when_callback_succeeds(self):
        sample = record()
        line, acquired, inherited, denied, absent, failure, polling, threshold = sample['trials']
        line['decision']['prompt']['binding']['index'] = 0
        acquired['active']['echo'] = True
        inherited['changed'] = True
        denied['observed']['callback'] = 'key:k'
        absent['successor'] = ''
        failure['preserved'] = False
        polling['observed']['callback'] = 'key:'
        threshold['decision']['picker'] = 'available'
        results = read(sample)
        for trial, field in zip(sample['trials'], ['binding', 'mode', 'mode', 'dispatch', 'successor', 'preserved', 'dispatch', 'binding']):
            self.assertFalse(results[trial['case']][field])

    def test_withdraw_unpaired_comparison(self):
        sample = record()
        sample['trials'][0]['decision']['inputs'][1]['foreground'] = False
        with self.assertRaisesRegex(ValueError, 'input control'):
            read(sample)
