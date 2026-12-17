import json
import unittest

from colour_path_read import ROOT, read


def sample():
    return json.loads((ROOT/'evidence/E92c.json').read_bytes())


class ColourPath(unittest.TestCase):
    def test_installed(self):
        outcomes = read(sample())
        self.assertEqual(len(outcomes), 25)
        self.assertTrue(all(outcomes.values()))

    def test_cells_and_emission_are_separate(self):
        data = sample()
        data['display']['results'][3]['rows'][0]['foreground'][2][1] = 0x5e87af
        data['rows'][15]['producer'] = data['rows'][3]['producer']
        data['rows'][24]['machine'] += b'PRT.END\n'.hex()
        self.assertEqual([k for k, ok in read(data).items() if not ok],
                         ['preserve complete', 'cube complete', 'shared complete'])

    def test_bad_configuration_or_control_invalidates(self):
        data = sample()
        data['rows'][7]['pager']['options'] = ['-FRX']
        with self.assertRaisesRegex(ValueError, 'pager setup'):
            read(data)
        data = sample()
        data['display']['results'][12]['rows'][0]['foreground'][1][1] = 66
        with self.assertRaisesRegex(ValueError, 'stage control'):
            read(data)

    def test_broken_reset_or_cleanup_cannot_hide_behind_wrong_advice(self):
        data = sample()
        row = data['rows'][3]
        row['report']['requested'] = 'rgb'
        row['pager']['pending'] = 1
        with self.assertRaisesRegex(ValueError, 'terminal restoration'):
            read(data)
        row['pager']['pending'] = 0
        row['converted'] = row['converted'].replace('1b5b306d', '')
        with self.assertRaisesRegex(ValueError, 'reset control'):
            read(data)
        del row['report']['reason']
        with self.assertRaisesRegex(ValueError, 'partial report'):
            read(data)

    def test_mismatched_observer_and_neighbours_withdraw_the_result(self):
        data = sample()
        observed = data['display']['results'][3]
        observed['rows'][0]['foreground'][3][0] = 1
        with self.assertRaisesRegex(ValueError, 'neighbours'):
            read(data)
        observed['hex'] = data['rows'][7]['pager']['output']
        with self.assertRaisesRegex(ValueError, 'observer input'):
            read(data)
