import hashlib
import json
from pathlib import Path
import unittest
from read import compare

ROOT = Path(__file__).parent


class WriterTest(unittest.TestCase):
    def setUp(self):
        self.run_record = json.loads((ROOT.parent / 'evidence/E37b.json').read_bytes())

    def test_original_and_changed_outcome(self):
        for field, name in [('recorder_sha256', 'writers.py'), ('child_sha256', 'writer.mjs')]:
            self.assertEqual(self.run_record[field], hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        self.assertEqual(compare(self.run_record)[0][2], 'framed')
        self.run_record['trials'][0]['writers'][0]['hex'] = '4142'
        self.assertEqual(compare(self.run_record)[0][2], 'other')

    def test_same_archive_at_both_receivers(self):
        latest = json.loads((ROOT.parent / 'evidence/E37c.json').read_bytes())
        pipe = json.loads((ROOT.parent / 'evidence/E38b.json').read_bytes())
        self.assertEqual(latest['sha256'], pipe['sha256'])
        self.assertEqual(latest['package'], '0.6.0')
        for field in ['recorder_sha256', 'child_sha256']:
            self.assertEqual(latest[field], self.run_record[field])
        # The observable contract is the complete frames and leading policy reason per channel.
        self.assertEqual(compare(latest), [
            (name, channel, 'framed' if channel == 'pty' else 'plain',
             'links.available' if channel == 'pty' else 'sink.redirected')
            for stdout in ['pty', 'pipe'] for stderr in ['pty', 'pipe']
            for name, channel in [('stdout', stdout), ('stderr', stderr)]
        ])

    def test_missing_or_mislabeled_writer_invalidates_the_trial(self):
        with self.assertRaisesRegex(ValueError, 'Empty'):
            compare(json.loads((ROOT / 'failed/E37.json').read_bytes()))
        self.run_record['trials'][0]['writers'][0]['tty'] = False
        with self.assertRaisesRegex(ValueError, 'descriptor'):
            compare(self.run_record)


class PipeTest(unittest.TestCase):
    def test_recorder_and_complete_payloads(self):
        for run in ['E38', 'E38b']:
            self.check_pipe(json.loads((ROOT.parent / 'evidence' / (run + '.json')).read_bytes()))

    def check_pipe(self, data):
        for field, name in [('recorder_sha256', 'pipe.py'), ('child_sha256', 'pipe.mjs')]:
            self.assertEqual(data[field], hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        self.assertEqual([r['role'] for r in data['trials']], ['human', 'human', 'pager', 'machine'])
        plain = b'{"status":"ready"}'
        for row, sgr in zip(data['trials'], [None, b'38;2;255;0;0', b'38;5;196', None], strict=True):
            self.assertTrue(row['fifo'])
            expected = b'\x1b[' + sgr + b'm' + plain + b'\x1b[0m' if sgr else plain
            self.assertEqual(bytes.fromhex(row['received']), expected)
            self.assertEqual(row['received'], row['output'])
