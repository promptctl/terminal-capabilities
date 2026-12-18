from unittest import TestCase
from ownership_read import load, read


class Ownership(TestCase):
    def setUp(self):
        self.source = [load(key) for key in ('E55','E114','E69','E70')]
        self.cases = load('E116')['cases']

    def failures(self):
        return [key for key,ok in read(*self.source,self.cases).items() if not ok]

    def test_destruction_of_identical_parent_choice(self):
        self.assertEqual(self.failures(),[])
        self.cases[2]['value'] = self.cases[2]['original']
        self.assertEqual(self.failures(),['palette.set/same/final'])

    def test_lost_orphaned_save(self):
        self.cases[9]['handoff'] = []
        self.assertEqual(self.failures(),['title.set/parent/handoff'])

    def test_broken_independent_observer(self):
        self.source[2]['cases'][0]['rows'][3]['titleEvents'] = []
        with self.assertRaisesRegex(ValueError,'shell overwritten'):
            self.failures()
