import json
import unittest

from identity_read import ROOT, LINUX, read, vte


def recorded():
    return json.loads((ROOT/'evidence/E85d.json').read_bytes())


class DisplayIdentity(unittest.TestCase):
    def test_installed(self):
        for evidence in ('E85c', 'E85d', 'E85e', 'E85f'):
            results = read(json.loads((ROOT/f'evidence/{evidence}.json').read_bytes()))
            self.assertEqual(len(results), 19)
            self.assertTrue(all(results.values()), results)

    def test_contrary_use_and_invalid_treatment(self):
        sample = recorded()
        sample['rows'][1]['result']['current']['advice']['action']['text'] = 'linked-label'
        self.assertFalse(read(sample)['alacritty 0.11.0 (8dbaa0b)'])
        sample['rows'][1]['request']['executable'] += ' fork'
        with self.assertRaises(ValueError):
            read(sample)

    def test_broken_provenance_and_route(self):
        sample = recorded()
        sample['rows'][1]['result']['current']['advice']['action']['route'] = []
        self.assertFalse(read(sample)['alacritty 0.11.0 (8dbaa0b)'])
        sample['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            read(sample)

    def test_policy_disagreement_and_failed_control(self):
        for path, engine in LINUX.items():
            raw = json.loads((ROOT/path).read_bytes())
            enabled = raw['vte_policy']['runs'][1]
            uri = enabled['link_target_at_cell']
            enabled['link_target_at_cell'] += '/other'
            enabled['link_targets_sampled'] = [enabled['link_target_at_cell']]
            self.assertFalse(vte(raw, ROOT/path, engine)[1])
            enabled['link_target_at_cell'] = uri
            enabled['link_targets_sampled'] = [uri]
            enabled['allow_hyperlink_readback'] = False
            with self.assertRaises(ValueError):
                vte(raw, ROOT/path, engine)
