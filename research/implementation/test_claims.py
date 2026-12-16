import json
import unittest

import claims
from claim_read import destination, URI
from claim_sources import build, evidence, LINUX_PATHS, resolve
from link_records import ROOT
from withdrawals_read import impacts, NATIVE, PARSER, WRAPPER


def saved():
    return json.loads(claims.INDEX.read_bytes())


class ClaimReplay(unittest.TestCase):
    def test_independent_population(self):
        index = saved()
        complete = claims.check(index)
        self.assertEqual(len(complete['claims']), 28)
        self.assertEqual(len(complete['trials']), 6)
        for key, claim in complete['claims'].items():
            self.assertEqual(claims.check(index, key)['claims'], {key: claim})

    def test_collisions_do_not_disable_neighbour(self):
        for left, right in [(build('E28'), evidence('E49c')), tuple(LINUX_PATHS.values())]:
            for expected, replacement in [(left, right), (right, left)]:
                index = saved()
                pins = index['sources']
                self.assertEqual(pins[left]['method'], pins[right]['method'])
                self.assertEqual(pins[left]['question'], pins[right]['question'])
                with self.assertRaisesRegex(ValueError, 'binding mismatch'):
                    resolve(index, expected, (ROOT/replacement).read_bytes())
                pins[expected] = pins[replacement]
                with self.assertRaisesRegex(ValueError, 'binding mismatch'):
                    resolve(index, expected)
                self.assertTrue(claims.check(index, PARSER)['claims'])

    def test_wrong_revision_reader_and_paths(self):
        index = saved()
        path = build('E28c')
        arm = 'tmux/3.4/native.delivery/true'
        self.assertEqual(index['sources'][path]['revision'], 'M07.4-r1')
        for field in ('revision', 'registration', 'instruments'):
            copy = saved()
            copy['sources'][path][field] = 'changed'
            with self.assertRaises(ValueError):
                claims.check(copy, arm)
        index['claims'][arm]['sources'] = [build('E28'), build('E28d')]
        with self.assertRaisesRegex(ValueError, 'missing comparison'):
            claims.check(index, arm)

    def test_ubuntu_paths_are_independent(self):
        index = saved()
        del index['sources'][LINUX_PATHS['0.76.0']]
        other = 'vte/0.84.0/osc8.parser'
        self.assertTrue(claims.check(index, other)['claims'][other]['rule']['supported'])

    def test_different_uri_preserves_label_controls(self):
        index = saved()
        challenge = claims.challenges(index)
        raw = bytes.fromhex(challenge['original']['output_hex'])
        self.assertEqual(destination(raw), URI)
        changed = bytes.fromhex(challenge['changed_target']['output_hex'])
        self.assertNotEqual(destination(changed), URI)
        self.assertEqual(changed.replace(destination(changed), URI), raw)
        lost = bytes.fromhex(challenge['failed_control']['output_hex'])
        self.assertIn(URI, lost)
        for broken in (lost, raw.replace(b'LINK', b'LOST'), raw.replace(b'\x1b]8;;\x1b\\', b'')):
            with self.assertRaises(ValueError):
                destination(broken)
        self.assertEqual(claims.check(index, WRAPPER)['trials'][0]['after'], 'path.unknown')

    def test_installed_attribution_and_retirement(self):
        index = saved()
        for mutate in (
            lambda trial: trial.update(retained=False),
            lambda trial: trial.update(register=False),
            lambda trial: trial['after']['parser'].update(at=0),
            lambda trial: trial['after']['transport']['native'].update(withdrawn=[]),
            lambda trial: trial['after']['audience'].update(action='native'),
            lambda trial: trial['after']['action'].update(text='plain-url'),
        ):
            caller = resolve(index, evidence('E89'))
            mutate(caller['trials'][4])
            with self.assertRaises(ValueError):
                impacts(index, caller, {r['id']: r for r in caller['rules']}, NATIVE)

    def test_disagreement_is_not_replaced_by_saved_summary(self):
        index = saved()
        index['claims'][PARSER]['rule']['supported'] = False
        with self.assertRaisesRegex(ValueError, 'retained claim'):
            claims.check(index, PARSER)
        self.assertTrue(claims.check(index, NATIVE)['claims'])
