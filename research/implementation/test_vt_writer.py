import json
import unittest

from colour_records import ROOT
from vt_writer_read import read


def sample(name='E93b'):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


class WriterVT(unittest.TestCase):
    def test_replay(self):
        for record, heading in [('E93', 'Initial comparison'), ('E93b', 'Package checks')]:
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
