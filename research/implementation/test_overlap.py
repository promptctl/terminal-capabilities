from unittest import TestCase
from overlap_read import load, read, recipient


class Overlap(TestCase):
    def setUp(self):
        self.browser = load('E108')
        self.ab = load('E109d')
        self.ba = load('E109f')
        self.setup = load('E109b')
        self.cases = load('E110b')['cases']
        self.chrome = self.browser['comparisons'][0]

    def outcomes(self):
        return read(self.browser, self.ab, self.ba, self.setup, self.cases)

    def test_receiver_changes_independently_of_hover_and_installed_decision(self):
        self.assertTrue(all(self.outcomes().values()))
        click = self.chrome['actions'][17]
        self.assertEqual(recipient(click, 'AB', False), 'old')
        hit, = click['received']
        hit.update(provider='B', registration=click['registration'], uri='action-B')
        self.assertEqual(recipient(click, 'AB', False), 'current')
        self.assertEqual([k for k,v in self.outcomes().items() if not v], ['browser/AB/stationary/2/2/target'])
        hit.update(uri='unexpected')
        self.assertEqual(recipient(click, 'AB', False), 'unintended')
        click['received'].append(hit)
        self.assertEqual(recipient(click, 'AB', False), 'duplicate')
        click['received'].clear()
        self.assertEqual(recipient(click, 'AB', False), 'absent')

    def test_failed_setup_cannot_be_used_as_reverse_order(self):
        self.ba = self.setup
        with self.assertRaisesRegex(ValueError, 'editor build'):
            self.outcomes()

    def test_dropped_neighbour(self):
        self.chrome['actions'].pop()
        with self.assertRaisesRegex(ValueError, 'coverage'):
            self.outcomes()

    def test_broken_prime(self):
        self.chrome['actions'][16]['received'].clear()
        with self.assertRaisesRegex(ValueError, 'reference destination'):
            self.outcomes()

    def test_unattributed_file_open(self):
        self.ba['actions'][6]['pending'].append(dict(kind='editor', target='probe'))
        with self.assertRaisesRegex(ValueError, 'attribution'):
            self.outcomes()

    def test_missing_ledger_entry(self):
        self.ab['editor']['events'].pop()
        with self.assertRaisesRegex(ValueError, 'editor ledger'):
            self.outcomes()

    def test_same_provider_wrong_offered_row(self):
        click = self.ab['actions'][36]
        self.assertEqual(recipient(click, 'AB', True), 'current')
        index = next(i for i,h in enumerate(self.ab['editor']['events']) if h == click['received'][0])
        for hit in (click['received'][0], self.ab['editor']['events'][index]):
            hit['row'] = 1
        self.assertEqual([k for k,v in self.outcomes().items() if not v], ['desktop/AB/moved/2/2/target'])
        for hit in (click['received'][0], self.ab['editor']['events'][index]):
            hit['row'] = None
        with self.assertRaisesRegex(ValueError, 'offered row'):
            self.outcomes()

    def test_installed_caller_hides_stale_registration(self):
        index = next(i for i,c in enumerate(self.cases) if c['outcome']['status'] == 'unsafe')
        wrong = self.cases[index]
        wrong['outcome'] = dict(status='exact', reason='dispatch.confirmed', encoding='plain')
        self.assertEqual([k for k,v in self.outcomes().items() if not v], [f'installed/{index}'])
