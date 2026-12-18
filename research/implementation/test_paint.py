from unittest import TestCase
from paint_read import load, read, installed


class Preview(TestCase):
    def setUp(self):
        self.raw, self.calibration = load('E117c'), load('E114')
        self.steps = self.raw['runs']['tmux']['child']['trials'][6]['stages']
        self.screen = self.steps['final']['screen']

    def challenged(self):
        return [k for k,ok in read(self.raw,self.calibration).items() if not ok]

    def test_independent_foreground_and_readback(self):
        self.assertEqual(self.challenged(),[])
        self.screen['patches'][3] = self.screen['patches'][8]
        self.assertEqual(self.challenged(),['tmux/6/final/index-fg'])
        self.steps['final']['entry']['reply'] = self.steps['preview']['entry']['reply']
        self.assertEqual(self.challenged(),['tmux/6/final/readback','tmux/6/final/index-fg'])

    def test_reference_stripe(self):
        self.screen['reference'] = [0,0,0]
        with self.assertRaisesRegex(ValueError,'reference colour'):
            self.challenged()

    def test_collapsed_swatch(self):
        self.screen['patches'][7] = self.screen['patches'][8]
        with self.assertRaisesRegex(ValueError,'RGB calibration'):
            self.challenged()

    def test_wrong_capture(self):
        self.screen['bits'] = self.steps['before']['screen']['bits']
        with self.assertRaisesRegex(ValueError,'stale frame'):
            self.challenged()

    def test_missing_takeover(self):
        self.raw['runs']['direct']['child']['trials'][4]['notified'] = False
        with self.assertRaisesRegex(ValueError,'stages'):
            self.challenged()

    def test_stack_is_not_a_recovery_receipt(self):
        cases = load('E118')['cases']
        cases[7]['handoff'][0]['outstanding'] = 'pop'
        self.assertEqual([k for k,ok in installed(self.raw,self.calibration,cases).items() if not ok],
                         ['direct/7/handoff'])
