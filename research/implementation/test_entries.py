from unittest import TestCase
from entries_read import load, read


class Entries(TestCase):
    def setUp(self):
        self.old, self.live, self.cases = load('E55'), load('E114'), load('E115')['cases']
        self.steps = self.live['runs']['direct']['child']['steps']

    def failures(self):
        return [k for k,v in read(self.old, self.live, self.cases).items() if not v]

    def test_only_pop_changes(self):
        self.assertEqual(self.failures(), [])
        self.steps['popped']['reply'] = self.steps['preview']['reply']
        self.assertIn('direct/stack', self.failures())
        self.assertNotIn('direct/restore', self.failures())

    def test_same_value_is_no_restore_control(self):
        self.steps['preview']['reply'] = self.steps['custom']['reply']
        with self.assertRaisesRegex(ValueError,'distinct previews'):
            self.failures()

    def test_late_reply_consumed(self):
        self.cases[4]['returned'] = ''
        self.assertEqual(self.failures(), ['direct/late/bytes'])
