import json
import unittest

from colour_records import ROOT
from depth_read import read


def sample(name='E91e'):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


class DepthComparison(unittest.TestCase):
    def test_before_and_after_review(self):
        for name, comparison in [('E91', 'pilot'), ('E91b', 'expanded'), ('E91c', 'interim'),
                                 ('E91d', 'blocked'), ('E91e', 'release')]:
            count = 32 if comparison == 'pilot' else 36
            results = read(sample(name), comparison)
            self.assertEqual(len(results), count+1)
            self.assertTrue(all(results.values()), results)

    def test_changed_colour_is_an_outcome_broken_reset_is_a_failed_control(self):
        record = sample()
        stream = bytes.fromhex(record['streams'][0])
        record['streams'][0] = stream.replace(b'94;135', b'96;135', 1).hex()
        self.assertEqual([name for name, ok in read(record).items() if not ok], ['database stdout'])
        record['rows'][0][0]['inferred'] = 'basic'
        record['streams'][0] = stream.replace(b'\x1b[0m', b'', 1).hex()
        with self.assertRaisesRegex(ValueError, 'reset control'):
            read(record)

    def test_stale_and_effective_reports_are_independently_identified(self):
        data = sample()
        data['rows'][8][0]['depth']['readings'] = [0]
        self.assertFalse(read(data)['stale stdout'])
        data['trials'][10]['writers'][0]['detached'] = False
        with self.assertRaisesRegex(ValueError, 'treatment'):
            read(data)

    def test_missing_reports_invalidate_even_contrary_advice(self):
        data = sample()
        result = data['rows'][9][1]
        result['inferred'] = 'rgb'
        del result['depth']['hint']['source']
        with self.assertRaisesRegex(ValueError, 'partial report'):
            read(data)

    def test_swapped_streams_cannot_confirm_the_choices(self):
        record = sample()
        record['streams'].reverse()
        self.assertFalse(read(record)['reports stderr'])
        record['rows'][0][0]['target'] = 'stderr'
        with self.assertRaisesRegex(ValueError, 'writer'):
            read(record)
