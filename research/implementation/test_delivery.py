"""Challenge the installed replay without rerunning terminal processes."""
import unittest
from delivery_read import compare, read
from session_records import load


class Delivery(unittest.TestCase):
    def test_retained_trial(self):
        self.assertTrue(all(read(load('E160c')).values()))

    def test_wrong_choice(self):
        record = load('E160c')
        record['cases']['private']['action']['writes'][0]['encoding'] = 'native'
        self.assertFalse(read(record)['private'])

    def test_extra_frame_on_excluded_writer(self):
        record = load('E160c')
        record['cases']['blocked']['bytes'].append(record['cases']['native']['bytes'][0])
        self.assertFalse(read(record)['blocked emitted bytes'])

    def test_receiver_and_failed_setup(self):
        args = [load(name) for name in ('E86b','E158c','E79b','E79c','E14')]
        cases = load('E160c')['cases']
        shot = args[1]['cases'][9]['sample']
        shot['seen']['grid']['labels'][0]['links'][2] = 'https://example.invalid/wrong'
        self.assertFalse(compare(cases, *args)['distinct private bytes'])
        shot['barrier']['hex'] = ''
        with self.assertRaisesRegex(ValueError, 'barrier'):
            compare(cases, *args)
