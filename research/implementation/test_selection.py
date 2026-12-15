import json
import unittest
from selection_read import ROOT, read


def run(ident):
    return json.loads((ROOT/'evidence'/f'{ident}.json').read_bytes())


class Selections(unittest.TestCase):
    def test_wrapped_denial_and_changed_provider(self):
        data = run('E75')
        rows = read(data)
        self.assertEqual(rows['external',True,'app',None,True], (False,0,False))
        self.assertEqual(rows['external',True,'tmux',None,True], (True,1,True))
        self.assertEqual(rows['off',False,'app','on',False], (False,1,False))
        key = 'off',False,'app','on',True
        self.assertEqual(rows[key], (False,1,True))
        data['trials'][-1]['changed'] = False
        self.assertEqual(read(data)[key], (False,1,False))
        data['trials'][1]['cap'] = []
        with self.assertRaisesRegex(ValueError,'effective setting'):
            read(data)

    def test_response_collisions_and_cancellation(self):
        data = run('E76')
        rows = read(data)
        for condition in ('deny-read','unavailable','empty'):
            self.assertEqual(rows[52,'clipboard','read',condition], (False,('empty',),0))
        self.assertEqual(rows[5522,'clipboard','read','deny-read'][1], ('EPERM',))
        self.assertEqual(rows[5522,'primary','write','over'][1], ('EFBIG',))
        self.assertEqual(rows[5522,'clipboard','read','cancel'], (False,(),3))
        self.assertEqual(rows[52,'primary','write','zellij-primary'], (True,(),0))
        self.assertEqual(rows[52,'primary','read','zellij-primary'], (False,('empty',),0))
        trial = next(t for t in data['trials'] if t['condition'] == 'zellij-primary' and t['operation'] == 'read')
        trial['statuses'] = ['seed']
        self.assertEqual(read(data)[52,'primary','read','zellij-primary'][1], ('seed',))
        data['trials'][0]['forwarded'] = False
        with self.assertRaisesRegex(ValueError,'ownership'):
            read(data)

    def test_cleanup_required(self):
        for name in ('E75','E76'):
            data = run(name)
            data['trials'][0]['cleared'] = False
            with self.assertRaisesRegex(ValueError,'cleanup'):
                read(data)
