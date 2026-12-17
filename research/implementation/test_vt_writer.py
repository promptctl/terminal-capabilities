import json
import unittest

from colour_records import ROOT
from vt_writer_read import read


def sample(name='E93f'):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


class WriterVT(unittest.TestCase):
    def test_replay(self):
        for record, heading in [('E93', 'Initial comparison'), ('E93b', 'Query comparison'), ('E93c', 'Replay checks'),
                                ('E93d', 'Reply checks'), ('E93e', 'Effect checks'), ('E93f', 'Package checks')]:
            outcomes = read(sample(record), heading)
            self.assertEqual(len(outcomes), 66)
            self.assertTrue(all(outcomes.values()))

    def test_wrong_bytes_challenge_broken_reset_invalidates(self):
        data = sample()
        stream = bytes.fromhex(data['streams'][0])
        data['streams'][0] = stream.replace(b'94;135', b'95;135', 1).hex()
        self.assertEqual([k for k, v in read(data).items() if not v], ['before/previous/stdout'])
        data['rows'][0]['input'] = True
        data['streams'][0] = stream.replace(b'\x1b[0m', b'', 1).hex()
        with self.assertRaisesRegex(ValueError, 'reset'):
            read(data)

    def test_incomplete_action_or_mode_invalidates(self):
        data = sample()
        del data['rows'][4]['action']['cause']
        with self.assertRaisesRegex(ValueError, 'partial action'):
            read(data)
        data = sample()
        del data['rows'][4]['vt']['mode']['flags']
        with self.assertRaisesRegex(ValueError, 'partial mode'):
            read(data)

    def test_scope_and_evidence(self):
        data = sample()
        data['rows'][4]['vt']['vt'] = True
        self.assertFalse(read(data)['before/current/stdout'])
        data['streams'].reverse()
        with self.assertRaisesRegex(ValueError, 'writer'):
            read(data)
        data['trials'][0]['outputs'][0]['mode']['flags'] = 7
        with self.assertRaisesRegex(ValueError, 'treatment'):
            read(data)
