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

    def test_missing_or_mislabeled_writer_invalidates_the_trial(self):
        with self.assertRaisesRegex(ValueError, 'Empty'):
            compare(json.loads((ROOT / 'failed/E37.json').read_bytes()))
        self.run_record['trials'][0]['writers'][0]['tty'] = False
        with self.assertRaisesRegex(ValueError, 'descriptor'):
            compare(self.run_record)
