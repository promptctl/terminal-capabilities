from unittest import TestCase
from session_records import load
from simple_read import read


class Startup(TestCase):
    def test_receipt_and_handoff(self):
        for name in ('E122', 'E123'):
            record = load(name)
            self.assertTrue(all(read(name, record).values()))
            row = record['cases']['keys']
            row['line'] = b'ABNEXT\n'.hex()
            self.assertFalse(read(name, record)['keys/next'])
            row['inject'] = ''
            with self.assertRaisesRegex(ValueError, 'keys fixture'):
                read(name, record)

    def test_broken_control_with_correct_result(self):
        name = 'E124'
        record = load(name)
        record['host']['runs']['direct']['child']['11']['reply'] = ''
        with self.assertRaisesRegex(ValueError, 'reference 11'):
            read(name, record)

    def test_false_dark_and_extra_write(self):
        name = 'E124'
        record = load(name)
        record['cases']['boolean']['handoff']['result'] = True
        record['cases']['pipe-out']['pipe'] = '1b'
        self.assertEqual([key for key, ok in read(name, record).items() if not ok], ['boolean/result', 'pipe-out/wire'])

    def test_exit_cannot_stand_in_for_restoration(self):
        name = 'E125'
        record = load(name)
        record['cases']['partial']['alive'] = False
        with self.assertRaisesRegex(ValueError, 'partial barrier'):
            read(name, record)

    def test_earlier_archive_and_missing_host(self):
        record = load('E124')
        record['sha256'] = load('E122')['sha256']
        with self.assertRaisesRegex(ValueError, 'package receipt'):
            read('E124', record)
        with self.assertRaisesRegex(ValueError, 'registration'):
            read('E124', load('E125'))
        record = load('E124')
        del record['host']
        with self.assertRaisesRegex(ValueError, 'private host'):
            read('E124', record)
