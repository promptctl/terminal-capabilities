import json
from pathlib import Path
import unittest

from interaction_read import events, frames, screens


def run(name):
    return json.loads((Path(__file__).parents[1] / 'evidence' / (name + '.json')).read_bytes())


class Interaction(unittest.TestCase):
    def test_cancel_and_lost_history(self):
        data = run('E59')
        result = screens(data)
        self.assertTrue(all(result['normal'].values()) and all(result['cancel'].values()))
        self.assertFalse(result['omit']['restored'])
        log = data['runs'][1]['result']
        log['final']['lines'][0] = ''
        self.assertFalse(screens(data)['cancel']['restored'])
        log['main']['lines'][0] = ''
        with self.assertRaisesRegex(ValueError, 'sentinel'):
            screens(data)

    def test_answer_and_paint(self):
        data = run('E60')
        for rows in frames(data).values():
            for row in rows:
                self.assertEqual(row, dict(pre=2, before=1, after=None, open_ink=0, closed_ink=985))
        frame = data['runs']['tmux']['child']['frames'][1]
        frame['images']['open']['pixels'] = frame['images']['closed']['pixels']
        self.assertEqual(frames(data)['tmux'][1]['open_ink'], 985)
        frame['images']['open']['pixels']['patches'][1]['count'] -= 1
        with self.assertRaisesRegex(ValueError, 'negative space'):
            frames(data)

    def test_inherited_modes_and_handoff(self):
        data = run('E63')
        result = events(data)
        self.assertTrue(all(r[k] for r in result for k in r if k != 'changed'))
        self.assertEqual(result[0]['changed'], [])
        log = data['runs'][0]['result']['log']
        log[-1]['data'] = 'next'
        self.assertFalse(events(data)[1]['successor'])
        log[1]['answer'] = log[1]['data']
        with self.assertRaisesRegex(ValueError, 'delivery'):
            events(data)
