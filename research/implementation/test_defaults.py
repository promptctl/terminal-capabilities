import json
from unittest import TestCase
from defaults_read import ROOT, read, load


class Defaults(TestCase):
    def setUp(self):
        self.panes = load('E111')
        self.kitty = json.loads((ROOT/'foundations/colour/E36.json').read_bytes())
        self.cases = load('E112')['cases']

    def outcomes(self):
        return read(self.panes,self.kitty,self.cases)

    def test_conflicting_background(self):
        self.assertTrue(all(self.outcomes().values()))
        self.panes['rows'][3]['child']['11'] = self.panes['rows'][4]['child']['11']
        self.assertEqual([k for k,v in self.outcomes().items() if not v],
                         ['fg=#e8d8c8,bg=#123456/bg','installed/3'])

    def test_missing_control(self):
        self.panes['rows'][1]['child']['end']['reply'] = ''
        with self.assertRaisesRegex(ValueError,'cursor'):
            self.outcomes()

    def test_pane_grants_display(self):
        pair = self.cases[2]['current']
        pair[1]['background'] = pair[0]['background']
        self.assertFalse(self.outcomes()['installed/2'])
