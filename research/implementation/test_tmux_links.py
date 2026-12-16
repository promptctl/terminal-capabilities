import json
import unittest

from tmux_links_read import ROOT, grid, read


def live():
    return json.loads((ROOT/'evidence/E86b.json').read_bytes())


class TmuxComparison(unittest.TestCase):
    def test_original_and_repeat(self):
        original = json.loads((ROOT/'evidence/E86.json').read_bytes())
        self.assertEqual(list(grid(original)), list(grid(live())))

    def test_installed(self):
        for file in ['E87.json', 'E87b.json', 'E87c.json']:
            sample = json.loads((ROOT/'evidence'/file).read_bytes())
            results = list(read(sample))
            self.assertEqual(len(results), 13)
            self.assertTrue(all(ok for _, _, ok in results), results)
            sample['rows'][1]['result']['advice']['action']['route'][0]['kind'] = 'native'
            self.assertFalse(list(read(sample))[1][2])
            sample['rows'][1]['request']['client']['visible'] = False
            with self.assertRaises(ValueError):
                list(read(sample))

    def test_valid_contrary_uri_and_id(self):
        data = live()
        row = data['rows'][2]
        wire = bytes.fromhex(row['observed']['hex']).replace(b'tmux1', b'other')
        row['observed']['hex'] = wire.hex()
        self.assertTrue(list(grid(data))[2]['exact_bytes'])
        row['observed']['hex'] = wire.replace(b'/id', b'/xx').hex()
        cells = row['parser']['grid']['labels'][0]['links']
        cells[1:6] = ['https://synthetic.invalid/xx']*5
        self.assertEqual(list(grid(data))[2]['native'], 'different')

    def test_failed_adjacent_control_readback_and_position(self):
        for i, old, new in [(0, b'[there]', b'Xthere]'), (0, b'[there]', b'[\x1b[1;1Hthere]'), (0, b'READY', b'[thereREADY'),
                            (1, b'\x1b[3;1H[', b'\x1b[1;1H[')]:
            data = live()
            observed = data['rows'][i]['observed']
            observed['hex'] = bytes.fromhex(observed['hex']).replace(old, new).hex()
            with self.assertRaises(ValueError):
                list(grid(data))
        data = live()
        data['rows'][0]['before']['option'] = 'on'
        with self.assertRaises(ValueError):
            list(grid(data))

    def test_a_linked_bracket_is_counterevidence(self):
        data = live()
        row = data['rows'][2]
        uri = b'https://synthetic.invalid/id'
        raw = bytes.fromhex(row['observed']['hex'])
        row['observed']['hex'] = raw.replace(b'[\x1b]', b'\x1b]').replace(b'\\there', b'\\[there').hex()
        row['parser']['grid']['labels'][0]['links'][0] = uri.decode()
        self.assertEqual(list(grid(data))[2]['native'], 'different')

    def test_missing_label_with_intact_controls(self):
        data = live()
        row = data['rows'][1]
        row['observed']['hex'] = bytes.fromhex(row['observed']['hex']).replace(b'there', b'', 1).hex()
        row['parser']['grid']['labels'].pop()
        effect = list(grid(data))[1]
        self.assertEqual(effect['wrapped'], 'absent')
        self.assertFalse(effect['exact_bytes'])
