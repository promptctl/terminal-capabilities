import json
import unittest

import claims
from claim_read import cells, destination, passthrough, per_client, repeated, widget, URI
from claim_sources import build, evidence, LINUX_PATHS, resolve
from link_records import ROOT
from withdrawals_read import register, impacts, NATIVE, PARSER, WRAPPER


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

    def test_vte_must_have_an_attributed_reading(self):
        index = saved()
        version = '0.76.0'
        host = resolve(index, LINUX_PATHS[version])
        caller = resolve(index, evidence('E85c'))
        for row in caller['rows']:
            if 'reading' in row['result']:
                row['result']['reading'] = None
        with self.assertRaisesRegex(ValueError, 'emitter'):
            list(widget(caller, host, version))

    def test_ubuntu_paths_are_independent(self):
        index = saved()
        del index['sources'][LINUX_PATHS['0.76.0']]
        other = 'vte/0.84.0/osc8.parser'
        self.assertTrue(claims.check(index, other)['claims'][other]['rule']['supported'])
        del index['sources'][evidence('E86b')]
        self.assertEqual(len(claims.check(index, PARSER)['trials']), 2)

    def test_repeat_requires_the_same_archives(self):
        index = saved()
        repeat = resolve(index, build('E28e'))
        repeat['runs'][0]['image_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'replication controls'):
            repeated(cells, resolve(index, build('E28b')), repeat)
        repeat = resolve(index, build('E28d'))
        repeat['provenance']['tmux_3.3_tar_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'replication controls'):
            repeated(passthrough, resolve(index, build('E28')), repeat)
        baseline = resolve(index, evidence('E88b'))
        baseline['sha256'] = '0f16dffb88c607526de64c026c43027cc19716c2485fb3d0d521c663900277fa'
        with self.assertRaisesRegex(ValueError, 'public'):
            register(baseline, 'E88b')
        with self.assertRaisesRegex(ValueError, 'package archive'):
            register(resolve(index, evidence('E89')), 'E89b')

    def test_partial_and_misdirected_links_cannot_confirm_a_negative(self):
        index = saved()
        grids = [resolve(index, build(name)) for name in ('E28b', 'E28e')]
        for old, new in (data['runs'] for data in grids):
            old['rows'][0][1]['extra'] = new['rows'][0][1]['extra']
        self.assertEqual(repeated(cells, *grids)[0]['supported'], 'contrary')

        data = resolve(index, evidence('E86b'))
        row = data['rows'][0]
        wire = bytes.fromhex(row['observed']['hex'])
        changed = b'https://synthetic.invalid/no'
        label = b'\x1b]8;;'+changed+b'\x1b\\there\x1b]8;;\x1b\\'
        row['observed']['hex'] = wire.replace(b'there', label).hex()
        row['parser']['grid']['labels'][0]['links'][1:6] = [changed.decode()]*5
        self.assertEqual(list(per_client(data))[0]['supported'], 'contrary')

    def test_reopened_link_outside_grid_window_challenges_native_delivery(self):
        data = resolve(saved(), evidence('E86b'))
        observed = data['rows'][2]['observed']
        raw = bytes.fromhex(observed['hex'])
        spill = b']\x1b]8;;'+URI+b'\x1b\\END\x1b]8;;\x1b\\'
        observed['hex'] = raw.replace(b']END', spill).hex()
        with self.assertRaisesRegex(ValueError, 'grid control'):
            list(per_client(data))

    def test_missing_label_does_not_remove_the_adjacent_controls(self):
        for arm, line, native in [(2, 0, 'contrary'), (3, 2, True)]:
            data = resolve(saved(), evidence('E86b'))
            row = data['rows'][arm]
            row['observed']['hex'] = bytes.fromhex(row['observed']['hex']).replace(b'there', b'', 1).hex()
            labels = row['parser']['grid']['labels']
            labels[:] = [item for item in labels if item['row'] != line]
            self.assertEqual(list(per_client(data))[arm]['supported'], native)

    def test_changed_wrapper_target_leaves_the_native_observation_intact(self):
        data = resolve(saved(), evidence('E86b'))
        row = data['rows'][3]
        wire = bytes.fromhex(row['observed']['hex'])
        changed = URI.replace(b'/id', b'/no')
        row['observed']['hex'] = wire.replace(b'id=sample;'+URI, b'id=sample;'+changed).hex()
        row['parser']['grid']['labels'][1]['links'][1:6] = [changed.decode()]*5
        self.assertTrue(list(per_client(data))[3]['supported'])

    def test_different_uri_preserves_label_controls(self):
        index = saved()
        challenge = claims.challenge(index)
        raw = bytes.fromhex(challenge['original']['output_hex'])
        self.assertEqual(destination(raw), URI)
        changed = bytes.fromhex(challenge['changed_target']['output_hex'])
        self.assertNotEqual(destination(changed), URI)
        self.assertEqual(changed.replace(destination(changed), URI), raw)
        lost = bytes.fromhex(challenge['failed_control']['output_hex'])
        self.assertIn(URI, lost)
        for broken in (lost, raw.replace(b'LINK', b'LOST'), raw.replace(URI, URI+b'\x07extra'), raw.replace(b'\x1b]8;;\x1b\\', b'')):
            with self.assertRaises(ValueError):
                destination(broken)
        self.assertEqual(claims.check(index, WRAPPER)['trials'][0]['after'], 'path.unknown')

    def test_installed_attribution_and_retirement(self):
        index = saved()
        for mutate in (
            lambda trial: trial['before']['parser'].update(disposition='withdrawn'),
            lambda trial: trial['after']['transport']['wrapped'].update(reason='rule.withdrawn'),
            lambda trial: trial.update(retained=False),
            lambda trial: trial.update(register=False),
            lambda trial: trial['after']['parser'].update(at=0),
            lambda trial: trial['after']['transport']['native'].update(withdrawn=[]),
            lambda trial: trial['after']['audience'].update(action='native'),
            lambda trial: trial['after']['action'].update(text='plain-url'),
        ):
            caller = resolve(index, evidence('E89b'))
            mutate(caller['trials'][4])
            with self.assertRaises(ValueError):
                impacts(index, caller, {r['id']: r for r in caller['rules']}, NATIVE)

    def test_disagreement_is_not_replaced_by_saved_summary(self):
        index = saved()
        index['claims'][PARSER]['rule']['supported'] = False
        with self.assertRaisesRegex(ValueError, 'retained claim'):
            claims.check(index, PARSER)
        self.assertTrue(claims.check(index, NATIVE)['claims'])
