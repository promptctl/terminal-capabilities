import json
import unittest
from adapters_read import ROOT, read, replay


def sample():
    return json.loads((ROOT/'evidence/E94c.json').read_bytes())


class AdapterComparisons(unittest.TestCase):
    def test_playback(self):
        for _, result in replay():
            self.assertTrue(all(result.values()))

    def test_observation_and_control(self):
        data = sample()
        clicks = data['browser']['cases'][1]['clicks']
        clicks[1][0]['uri'] += '/wrong'
        self.assertFalse(read(data)['cells.relay'])
        clicks[0] = clicks[1]
        with self.assertRaisesRegex(ValueError, 'click control'):
            read(data)

    def test_withheld_input_and_plain_bytes(self):
        data = sample()
        data['rows'][1]['frame'] = data['rows'][2]['frame']
        data['browser']['cases'][0]['frame'] = data['rows'][1]['frame']
        self.assertFalse(read(data)['pipe'])
        data['rows'][-1]['descriptor']['isTTY'] = True
        with self.assertRaisesRegex(ValueError, 'writer'):
            read(data)
