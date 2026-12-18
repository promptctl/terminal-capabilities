from unittest import TestCase
from dispatch_read import read, load


class Dispatch(TestCase):
    def setUp(self):
        self.native = load('E106')
        self.provider = load('E106b')
        self.cases = load('E107b')['cases']

    def outcomes(self):
        return read(self.native, self.provider, self.cases)

    def test_changed_dispatch_same_label(self):
        self.assertTrue(all(self.outcomes().values()))
        row = self.provider['visits'][13]
        row['stationary'] = row['moved'][5]
        self.assertEqual([k for k,v in self.outcomes().items() if not v], ['M31.1b/13/stationary'])

    def test_missing_neighbour(self):
        self.native['visits'][0]['moved'].pop()
        with self.assertRaisesRegex(ValueError, 'coverage'):
            self.outcomes()

    def test_broken_prime(self):
        self.provider['visits'][13]['prime']['callbacks'].clear()
        with self.assertRaisesRegex(ValueError, 'prime'):
            self.outcomes()

    def test_changed_decision(self):
        self.cases[0]['sweep']['text'] = 'include-url'
        self.assertFalse(self.outcomes()['M31.1/0/decision'])
