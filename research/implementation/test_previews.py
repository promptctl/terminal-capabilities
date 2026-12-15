import json
import unittest

from previews_read import read, ROOT


def run(ident):
    return json.loads((ROOT/'evidence'/f'{ident}.json').read_bytes())


class PreviewTests(unittest.TestCase):
    def test_filtered_and_advertised(self):
        data = run('E72')
        results = read(data)
        self.assertEqual(results['filter']['boxes'], [None]*4)
        self.assertIsNone(results['fixed']['boxes'][2])
        self.assertIsNotNone(results['fixed']['boxes'][3])
        data['trials'][2]['rows'][1]['pixels'] = data['trials'][0]['rows'][1]['pixels']
        self.assertIsNotNone(read(data)['filter']['boxes'][0])

    def test_changed_native_multipart_paint(self):
        data = run('E74')
        result = read(data)
        self.assertEqual(result['cell']['boxes'], result['joined']['boxes'])
        self.assertEqual(result['native-parts']['boxes'], [None]*4)
        data['trials'][3]['rows'][1]['pixels'] = data['trials'][0]['rows'][1]['pixels']
        self.assertEqual(read(data)['native-parts']['boxes'][0], result['cell']['boxes'][0])

    def test_control_loss(self):
        for ident in ('E72','E74'):
            data = run(ident)
            data['trials'][0]['rows'][0]['pixels'] = data['trials'][0]['rows'][1]['pixels']
            with self.assertRaisesRegex(ValueError, 'residual tile'):
                read(data)
            data = run(ident)
            data['trials'][-1]['disposed'] = False
            with self.assertRaisesRegex(ValueError, 'cleanup'):
                read(data)
