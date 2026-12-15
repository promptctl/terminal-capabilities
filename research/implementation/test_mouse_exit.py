import json
import unittest
from mouse_exit_read import ROOT, read


class MouseExit(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/'evidence/E62f.json').read_bytes())

    def test_acknowledged_restoration_can_leave_a_click(self):
        self.assertEqual(read(self.data)['tracking'],dict(reports=True,click=True))
        first = self.data['trials'][0]
        first['next']['click'] = first['active']['click']
        self.assertEqual(read(self.data)['tracking'],dict(reports=True,click=False))

    def test_unresponsive_control(self):
        self.data['trials'][-1]['next']['click'] = []
        with self.assertRaisesRegex(ValueError,'omission control'):
            read(self.data)
