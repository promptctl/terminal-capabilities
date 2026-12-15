import json
from pathlib import Path
import unittest

from surfaces_read import progress, attention


def load(key):
    return json.loads((Path(__file__).parents[1] / 'evidence' / (key+'.json')).read_bytes())


class Surfaces(unittest.TestCase):
    def test_progress_or_another_alert(self):
        data = load('E67')
        result = progress(data)
        self.assertEqual(result['bar']['values'], [None,30,30,30,30,'indeterminate',100,None,12,None,None])
        self.assertEqual(result['bar']['alerts'], [0]*11)
        for route in ['alert', 'both']:
            self.assertEqual(result[route]['alerts'], list(range(11)))
        for route in ['none', 'filtered']:
            self.assertEqual(result[route], dict(alerts=[0]*11, values=[None]*11))
        rows = data['paths']['bar']['rows']
        rows[5]['value'] = 0
        self.assertEqual(progress(data)['bar']['values'][5], 0)
        rows[1]['value'] = None
        with self.assertRaisesRegex(ValueError, 'positive'):
            progress(data)

    def test_reply_and_dismissal(self):
        data = load('E68')
        result = attention(data)
        self.assertTrue(all(result['complete'][0].values()))
        self.assertFalse(result['no-return'][0]['returned'])
        self.assertFalse(result['no-close'][0]['dismissed'])
        self.assertEqual([r['returned'] for r in result['broadcast']], [True, False])
        clicked = data['trials'][0]['log'][6]['states'][0]
        clicked['delivered'] = ['other']
        self.assertFalse(attention(data)['complete'][0]['returned'])
        clicked['generated'] *= 2
        with self.assertRaisesRegex(ValueError, 'callback count'):
            attention(data)

    def test_title_stack_is_not_badge_recovery(self):
        from surfaces_read import pane, titles
        sample = load('E69')
        stack, no_stack = titles(sample)
        self.assertEqual(stack['pop'], ['custom', 'custom', 'rgb(140, 0, 0)', 'B', 'busy'])
        self.assertEqual(no_stack['pop'][0], 'shell')
        self.assertTrue(stack['restored'] and no_stack['restored'])
        sample['cases'][0]['rows'][-1]['status'] = 'busy'
        self.assertFalse(titles(sample)[0]['restored'])
        sample['cases'][0]['interrupted'] = False
        with self.assertRaisesRegex(ValueError, 'title controls'):
            titles(sample)
        session = load('E69b')
        self.assertEqual(pane(session), [(t,'window') for t in ('custom','preview','shell','custom')])
        session['gone'] = False
        with self.assertRaisesRegex(ValueError, 'teardown'):
            pane(session)

    def test_cursor_colour_focus_and_pointer(self):
        from surfaces_read import cursors
        sample = load('E70')
        plain, adapted = cursors(sample)
        self.assertEqual(set(plain['styles'].values()), {'text'})
        self.assertEqual(adapted['styles']['inner-cleanup'], 'wait')
        self.assertEqual(adapted['styles']['outer-cleanup'], 'crosshair')
        for row in [plain, adapted]:
            self.assertTrue(row['refocused'] and row['changed'] and row['restored'])
            self.assertFalse(row['reset_custom'])
            self.assertEqual([row['counts'][name] for name in ('parent','shape','nested','blur')], [288,24,12,68])
        steps = sample['cases'][1]['rows']
        steps[-1]['pixels'] = steps[-2]['pixels']
        self.assertFalse(cursors(sample)[1]['restored'])
        steps[5]['focused'] = True
        with self.assertRaisesRegex(ValueError, 'focus'):
            cursors(sample)
