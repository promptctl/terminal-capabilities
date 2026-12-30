"""Challenge the proposed answer and the observer separately, using disposable copies."""
import unittest
from layers_read import read, load, wire


class Layers(unittest.TestCase):
    def test_installed(self):
        for record in ('E159b', 'E159c'):
            self.assertTrue(all(read(load(record)).values()))

    def test_wrong_advice(self):
        for check, path, value in [
            ('ssh-pipe.actions', ['transport','ssh-pipe','query','action'], 'decline'),
            ('zellij.actions', ['transport','zellij','link','action'], 'text'),
            ('ssh-pipe.query', ['transport','ssh-pipe','query','responder'], 0),
            ('zellij.link', ['transport','zellij','link','outcome'], 'blocked'),
            ('features.1', ['features',1,'action'], 'native'),
            ('gap', ['origin',1,'responder'], 1),
            ('limits', ['boundaries',1,'action'], 'wrapped'),
            ('identity', ['contrast',1,'endpoint'], 'unsupported'),
            ('10.reason', ['wire',10,'opaque'], 'gate.off'),
            ('13.size', ['wire',13,'sizes'], [1,2]),
            ('15.origin', ['wire',15,'responder'], 0)]:
            with self.subTest(check=check):
                record = load('E159c')
                item = record['cases']
                for key in path[:-1]:
                    item = item[key]
                item[path[-1]] = value
                self.assertFalse(read(record)[check])

    def test_receiver(self):
        trial = load('E158c')
        cases = trial['cases']
        cases[13]['sample']['seen']['grid']['labels'][0]['links'][3] = 'https://example.org/changed'
        cases[9]['sample']['seen']['grid']['labels'][0]['links'][6] = 'https://example.org/study'
        cases[4]['sample']['outer']['hex'] = b'[there]END'.hex()
        cases[12]['sample']['early']['hex'] = ''
        cases[15]['sample']['later']['hex'] = ''
        checks = wire(trial, load('E159c')['cases']['wire'])
        self.assertEqual({key for key, ok in checks.items() if not ok},
                         {'13.target','9.target','4.target','12.local','15.origin'})

    def test_broken_controls(self):
        for case, key, value, error in [(2,'after',None,'order'), (10,'tmux_closed',False,'teardown'),
                                         (17,'parser_exit',1,'teardown')]:
            trial = load('E158c')
            trial['cases'][case][key] = value
            with self.assertRaisesRegex(ValueError, error):
                wire(trial, load('E159c')['cases']['wire'])
        trial = load('E158c')
        trial['cases'][5]['sample']['barrier']['hex'] = ''
        with self.assertRaisesRegex(ValueError, 'barrier'):
            wire(trial, load('E159c')['cases']['wire'])
