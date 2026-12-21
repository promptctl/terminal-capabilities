from unittest import TestCase
from session_records import load
from simple_read import read


class Startup(TestCase):
    def test_receipt_and_handoff(self):
        for name in ('E122', 'E123'):
            record = load(name)
            self.assertTrue(all(read(record).values()))
            row = record['cases']['keys']
            row['line'] = b'ABNEXT\n'.hex()
            self.assertFalse(read(record)['keys/next'])
            row['inject'] = ''
            with self.assertRaisesRegex(ValueError, 'keys fixture'):
                read(record)

    def test_broken_control_with_correct_result(self):
        record = load('E122')
        record['host']['runs']['direct']['child']['11']['reply'] = ''
        with self.assertRaisesRegex(ValueError, 'reference 11'):
            read(record)

    def test_false_dark_and_extra_write(self):
        record = load('E122')
        record['cases']['boolean']['handoff']['result'] = True
        record['cases']['pipe-out']['pipe'] = '1b'
        self.assertEqual([key for key, ok in read(record).items() if not ok], ['boolean/result', 'pipe-out/wire'])

    def test_exit_cannot_stand_in_for_restoration(self):
        record = load('E123')
        record['cases']['partial']['alive'] = False
        with self.assertRaisesRegex(ValueError, 'partial barrier'):
            read(record)
