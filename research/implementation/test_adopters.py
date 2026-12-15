"""Test changes to actual recipient outcomes separately from control failures."""
import json
from pathlib import Path
import unittest

from adopters_read import command, renderer, server
import audience_read
import pilot_read
import paste_read

HERE = Path(__file__).resolve().parents[1] / 'evidence'


def load(name):
    return json.loads((HERE / (name + '.json')).read_bytes())


class Adoption(unittest.TestCase):
    def test_diagnosis_on_shared_descriptor(self):
        data = load('E64')
        self.assertTrue(all(r['valid'] and r['human'] and r['passive'] for r in command(data)))
        row = data['trials'][-1]
        self.assertIsNone(row['stderr'])
        stream = row['stdout']
        stream['utf8'] = stream['utf8'].replace('missing tc-absent', 'missing tc-other!')
        self.assertFalse(command(data)[-1]['valid'])
        stream['eof'] = False
        with self.assertRaisesRegex(ValueError, 'incomplete stream'):
            command(data)

    def test_public_input_and_recovery(self):
        data = load('E65')
        self.assertTrue(all(all(r.values()) for r in renderer(data).values()))
        data['screens'][-1][-1]['paste'] = True
        self.assertFalse(renderer(data)['error']['restored'])
        data['result'][-1]['events'].pop()
        self.assertFalse(renderer(data)['error']['events'])
        data['result'][-1]['count'] = 2
        with self.assertRaisesRegex(ValueError, 'owner'):
            renderer(data)

    def test_membership_and_redaction(self):
        data = load('E66')
        source = HERE/'E66b.json'
        self.assertTrue(all(server(data, source).values()))
        data['result']['after']['paste'][1] = 'set'
        data['result']['after']['links'][1]['scope']['recipient'] = 'private-three'
        changed = server(data, source)
        self.assertFalse(changed['redacted'] or changed['isolated'])
        data['result']['after']['generations'][1] = 1
        with self.assertRaisesRegex(ValueError, 'replacement'):
            server(data, source)

    def test_installed_controls(self):
        samples = [load(k) for k in ['E64', 'E65', 'E65b', 'E65c', 'E66', 'E66b']]
        self.assertEqual(len({r['sha256'] for r in samples}), 1)
        pilot = pilot_read.read(samples[2])
        self.assertTrue(all(r['key_order'] and r['line_intact'] for r in pilot))
        self.assertTrue(any(r['case'][2] for r in pilot))
        picker = paste_read.read(samples[3])
        self.assertEqual([r['case'] for r in picker if not r['paste_same']], ['restore', 'write-restore'])
        members = audience_read.read(samples[5])
        self.assertTrue(all(r['agreement'] for r in members))

    def test_revised_keyboard_boundary_preserves_installed_caller_outcomes(self):
        # The public advice changed only for invalid keyboard inputs. Preserve all recipient outcomes.
        clean = lambda rows: [{k:v for k,v in row.items() if not k.endswith('_ns')} for row in command(rows)]
        self.assertEqual(clean(load('E64')), clean(load('E77')))
        self.assertEqual(renderer(load('E65')), renderer(load('E78')))
        self.assertEqual(server(load('E66'),HERE/'E66b.json'), server(load('E79'),HERE/'E79b.json'))
        samples = [load(k) for k in ['E77','E78','E78b','E78c','E79','E79b']]
        self.assertEqual(len({r['sha256'] for r in samples}), 1)
        for reader, original, current in [(pilot_read,'E65b','E78b'), (paste_read,'E65c','E78c'),
                                           (audience_read,'E66b','E79b')]:
            self.assertEqual(reader.read(load(original)),reader.read(load(current)))
