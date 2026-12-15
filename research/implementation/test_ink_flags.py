import json
import unittest
from ink_flags_read import read, ROOT


class InkFlags(unittest.TestCase):
    def test_change_exit_while_preserving_successor(self):
        data = json.loads((ROOT/'evidence/E61j.json').read_bytes())
        self.assertTrue(all(all(r.values()) for r in read(data).values()))
        row = data['trials'][0]
        row['exited'][4] = row['active'][4]
        self.assertFalse(read(data)[row['route']]['restored'])
        self.assertTrue(read(data)[row['route']]['next_line'])

    def test_failed_launch_control(self):
        data = json.loads((ROOT/'evidence/E61j.json').read_bytes())
        row = data['trials'][0]
        row['active'][4] = row['before'][4]
        with self.assertRaisesRegex(ValueError, 'mode controls'):
            read(data)
