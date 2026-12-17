"""Distinguish a challenged writer prediction from a failed control."""
import json
import os
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from foreground_read import ROOT, foreground, kitty, load, replay
if os.name == 'posix':
    from foreground import collect, private_pty


@skipUnless(os.name == 'posix', 'live PTY harness')
class PrivateSession(TestCase):
    def test_missing_executable_is_a_setup_receipt(self):
        with patch('foreground.run', side_effect=FileNotFoundError), patch('sys.stderr'):
            result = collect()
        self.assertEqual((result['stage'], result['failure']), ('setup', 'FileNotFoundError'))
        self.assertIs(result['removed'], True)
        self.assertNotIn('child', result)

    def test_refusal_leaves_input_alone(self):
        for active, names in ((False, ('a', 'a')), (True, ('a', 'b'))):
            endpoint = Mock()
            endpoint.foreground.return_value = active
            endpoint.grid.return_value = [80, 24]
            with (self.subTest(active=active), patch.dict('os.environ', TERM='xterm'),
                  patch('os.ttyname', side_effect=names), patch('termios.tcsetattr') as change,
                  self.assertRaisesRegex(RuntimeError, 'foreground child')):
                with private_pty(endpoint, {}):
                    self.fail('unpaired')
            endpoint.enter.assert_not_called()
            change.assert_not_called()

    def test_lost_output_still_restores_input(self):
        endpoint, data = Mock(), {}
        endpoint.grid.return_value = [80, 24]
        endpoint.foreground.return_value = True
        with (patch.dict('os.environ', TERM='xterm'), patch('os.ttyname', return_value='a'),
              patch('foreground.emit', side_effect=[None, OSError('closed')]),
              patch('termios.tcgetattr', return_value=endpoint.initial),
              patch('termios.tcsetattr') as restore, self.assertRaisesRegex(OSError, 'closed')):
            with private_pty(endpoint, data):
                pass
        restore.assert_called_once()
        self.assertIs(data['restored'], True)


class Foreground(TestCase):
    def setUp(self):
        self.win, self.mac, self.ubuntu = map(load, ('E96', 'E97b', 'E98'))

    def read(self):
        return foreground(self.win, self.mac, self.ubuntu)

    def test_live_and_installed(self):
        self.assertEqual(len(self.read()), 8)
        for key in ('E99', 'E99b'):
            outcomes = replay(load(key), pilot=key == 'E99')
            self.assertEqual(len(outcomes), 32)
            self.assertTrue(all(outcomes.values()))

    def test_failed_mac_restoration_overrides_zero_exit(self):
        data = json.loads((ROOT/'failed/E97.json').read_bytes())
        self.assertEqual(data['exit'], 0)
        with self.assertRaisesRegex(ValueError, 'restoration'):
            kitty(data, True)

    def test_missing_window_is_not_a_rejection(self):
        row, = [row for row in self.win['cases'] if row['case'] == 'windows-terminal-native']
        row['host']['done'] = False
        with self.assertRaisesRegex(ValueError, 'Windows launch or cleanup'):
            self.read()

    def test_controls_require_observations(self):
        child = self.mac['child']
        for record, name, change in ((child, 'active', {}), (child, 'pending', False), (child, 'key', ''),
                                     (child['samples'][0]['probes']['unknown'], 'response', None),
                                     (self.ubuntu['second'], 'focused', 'false'),
                                     (self.win['cleanup'], 'unregistered', 'false')):
            with self.subTest(name=name), patch.dict(record, {name: change}), self.assertRaises(ValueError):
                self.read()

    def test_missing_pane_identity_or_executable(self):
        for key in ('first', 'second', 'blank'):
            self.ubuntu[key]['id'] = None
        with self.assertRaisesRegex(ValueError, 'missing pane'):
            self.read()
        self.mac.pop('executable')
        with self.assertRaisesRegex(ValueError, 'binaries'):
            self.read()

    def test_spacing_alone_misses_one_row_of_displacement(self):
        row, = [row for row in self.win['cases'] if row['case'] == 'windows-terminal-native']
        for box in row['host']['second']['patches']:
            box[1] -= 19
            box[3] -= 19
        self.assertEqual([k for k, ok in self.read().items() if not ok], ['windows-terminal-native/1'])

    def test_missing_and_displaced_pixels_challenge_two_visits(self):
        self.ubuntu['first']['patches'].pop()
        for box in self.ubuntu['second']['patches']:
            box[0] += 12
            box[2] += 12
        self.assertEqual([k for k, ok in self.read().items() if not ok], ['kitty-ubuntu/0', 'kitty-ubuntu/1'])

    def test_missing_or_stale_grids_invalidate_observation(self):
        data = load('E99b')
        for value in (None, {}, data['grids'][4]):
            data['grids'][1] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'observer grid'):
                replay(data)

    def test_complete_different_grid_challenges_one_visit(self):
        data = load('E99b')
        data['grids'][0]['spans'][0][3] = 0
        self.assertEqual([k for k, ok in replay(data).items() if not ok], ['windows-terminal-native/0/measured'])

    def test_complete_alternative_is_not_a_partial_frame(self):
        data = load('E99b')
        first = data['decisions'][0]
        data['received'] = b'READY'.hex() + data['received'][first['length']*2:]
        first['length'] = 5
        data['grids'][0] = data['grids'][1]
        self.assertFalse(replay(data)['windows-terminal-native/0/measured'])

    def test_broken_replay_cannot_support_inference(self):
        data = load('E99b')
        for record, name, change in ((data, 'grids', data['grids'][:-1]), (data, 'received', data['received']+'00'),
                                     (data['decisions'][0], 'length', 1), (data['decisions'][1], 'ns', True),
                                     (data['sources'], 'E96', 'unpaired')):
            with self.subTest(name=name), patch.dict(record, {name: change}), self.assertRaises(ValueError):
                replay(data)
