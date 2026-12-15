"""Challenge the choice independently from the validity of the comparison."""
import json
from pathlib import Path
import unittest

from delegation_read import alternatives, span


def record(identifier):
    return json.loads((Path(__file__).resolve().parents[1]/'evidence'/(identifier + '.json')).read_bytes())


class Delegation(unittest.TestCase):
    def test_first_frame(self):
        sample, control = record('E80'), record('E78')
        rows = span(sample, control)
        self.assertEqual(rows['control'], dict(link='osc8/include-url', support='supported', colour='rgb',
                                               line='underline.single', ink='underline.colour'))
        self.assertEqual(rows['unseeded'], dict(rows['control'], line='plain', ink='plain'))
        self.assertEqual(rows['hyperlink'], rows['unseeded'])
        self.assertEqual(rows['underline.single'], dict(rows['control'], ink='plain'))
        self.assertEqual(rows['underline.colour'], dict(rows['control'], line='plain'))
        self.assertEqual(rows['no-build'], dict(rows['unseeded'], link='plain-url', support='unknown'))
        self.assertEqual(rows['no-hint'], dict(rows['unseeded'], colour='plain'))
        self.assertEqual(rows['neither'], dict(rows['no-build'], colour='plain'))
        self.assertEqual(rows['older'], dict(rows['no-build'], support='unsupported'))
        trial = sample['rows'][1]
        self.assertEqual(trial['result']['hyperlink']['parser']['rules'][0]['citation']['finding'], 'F07')
        self.assertIn(1, sample['rows'][0]['result']['underline.curly']['discarded'])
        trial['result']['underline.curly']['action']['text'] = 'underline.single'
        self.assertEqual(span(sample, control)['unseeded']['line'], 'underline.single')
        trial['target']['observations'] = sample['rows'][0]['target']['observations']
        with self.assertRaisesRegex(ValueError, 'changed treatment'):
            span(sample, control)

    def test_fallbacks(self):
        sample, control = record('E81'), record('E78')
        rows = alternatives(sample, control)
        self.assertEqual(rows['yes'], rows['unknown'])
        self.assertEqual(rows['yes']['prose'], 'preserve')
        self.assertEqual(rows['no'], rows['conflict'])
        self.assertEqual(rows['no'], dict(prose='reroute', italic='reroute', link='plain-url',
                                          preview='text', progress='in-band'))
        self.assertEqual(rows['absent'], dict(raw='cooked', keyboard='available', mouse='preserve'))
        self.assertEqual(rows['allow'], dict(rows['absent'], raw='input.raw'))
        self.assertEqual(rows['deny'], dict(rows['absent'], keyboard='blocked'))
        sample['rows'][2]['result']['progress'] = {'kind': 'skip'}
        self.assertEqual(alternatives(sample, control)['no']['progress'], 'skip')
        sample['cleaned'] = False
        with self.assertRaisesRegex(ValueError, 'run'):
            alternatives(sample, control)

    def test_scope_and_release(self):
        sample, control = record('E80'), record('E78')
        for key, value in [('caller', ''), ('sha256', 'different'), ('exit', 1), ('method', 'M28.1')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                span({**sample, key: value}, control)
        sample['rows'][0]['target']['scope']['generation'] += 1
        with self.assertRaisesRegex(ValueError, 'writer'):
            span(sample, control)
