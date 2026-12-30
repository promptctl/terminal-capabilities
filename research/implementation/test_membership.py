"""Challenge each scored effect while keeping setup intact."""
import unittest
from membership_read import compare, read, load


class Membership(unittest.TestCase):
    def test_retained(self):
        self.assertTrue(all(read(load('E161b')).values()))

    def test_success_and_failure(self):
        cases = load('E161b')['cases']
        result = cases['result']
        result['after']['receivers'][1]['targets'][6] = ['https://example.org/study']
        result['successor'].append(result['successor'][1])
        result['expired']['applied'] = True
        result['unaffected']['seen'].append('reset')
        self.assertEqual({key for key, ok in compare(cases).items() if not ok},
            {'after recipients','successor input','replacement withdrew old state','unaffected reading'})
        result['after']['receivers'][0]['grid'][0] = 81
        with self.assertRaisesRegex(ValueError,'paired grid'):
            compare(cases)
