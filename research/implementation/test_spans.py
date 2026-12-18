from unittest import TestCase
from spans_read import read, load


class Spans(TestCase):
    def setUp(self):
        self.data = [load(id) for id in ('E104', 'E104b', 'E105b')]

    def test_independent_destination_and_neighbour(self):
        self.assertTrue(all(read(*self.data).values()))
        visits = self.data[-1]['observer']['visits']
        visits[0]['cells'][6][5] = None
        visits[3]['cells'][7][1] = True
        self.assertEqual([key for key, ok in read(*self.data).items() if not ok],
                         ['direct/red/installed', 'screen/yellow/installed'])

    def test_changing_a_second_decision(self):
        self.data[-1]['rows'][4]['plan']['foreground'] = 'basic'
        self.assertFalse(read(*self.data)['withdrawal'])

    def test_uncontrolled_receipt(self):
        self.data[0]['rows'][0]['writer']['sent'] = 0
        with self.assertRaisesRegex(ValueError, 'writer'):
            read(*self.data)

    def test_no_seed_in_discovery(self):
        self.data[-1]['inputs'][0]['target']['observations'] = [{'value': True}]
        with self.assertRaisesRegex(ValueError, 'input pairing'):
            read(*self.data)
