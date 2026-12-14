"""Cross-check the published corpus and rehearse a correction without editing the records."""
import json
import unittest

from report import ROOT, activation, digest, field_comparison, report, trace


def record(key):
    return json.loads((ROOT / 'evidence' / (key + '.json')).read_text())


class ReportTest(unittest.TestCase):
    def test_published_instruments(self):
        tools = {'E01': 'capture.py', 'E02': 'capture.py', 'E03': 'replicate.py',
                 'E04': 'display/capture.py', 'E06': 'responders.py', 'E07': 'display/probe.mjs',
                 'E08': 'display/activate.mjs', 'E09': 'sources.py', 'E10': 'callers.py',
                 'E11': 'delivery.py', 'E14': 'clients.py', 'E15': 'npm_field.py',
                 'E16': 'fzf_field.py', 'E17': 'native.py', 'E19': 'ink_field.py'}
        for key, path in tools.items():
            item = record(key)
            self.assertEqual(digest(ROOT / path), item.get('recorder_sha256') or item['instrument_sha256'], key)
        for path, expected in record('E05')['capture']['sha256'].items():
            self.assertEqual(digest(ROOT / 'detectors' / path), expected)
        self.assertEqual(digest(ROOT / 'npm-display.mjs'), record('E15')['display_sha256'])
        for key, directory in [('E17', 'keyboard'), ('E18', 'ink')]:
            for path, expected in record(key)['inputs'].items():
                self.assertEqual(digest(ROOT / directory / path), expected)

    def test_archived_instruments(self):
        # The study registered in read_npm.py at eb85573 predates stricter link validation.
        self.assertEqual(record('E15')['protocol_sha256'],
                         '86248006e3f1185e4e808a5b49472d571de9b954f1ba8d5310e40bbc3e559681')
        # 71efa1c predates the additional ECHO contrast.
        self.assertEqual(record('E18')['recorder_sha256'],
                         '391030b7624ec12c62b77946958086fcd79f73ebb49aebd0bf091fef5937b5e2')
        # 9cd576b received the prompt and enable together.
        self.assertEqual(record('E20')['recorder_sha256'],
                         '7f6bf6010f66064020ad6221d82eecc38b3b70af7d28552bbc9616f07b7afee6')
        # Verified with git show against 6fe6569 (E12, E13) and ae9592b (P08b).
        pilot = json.loads((ROOT / 'failed/P08b.json').read_bytes())
        for item, sha256 in [
            (record('E12'), 'eb782bcd916d2c6f10f45b60d19c19dcf51c7e52e545aee624a134ebe76e55b4'),
            (record('E13'), '4469c9a88c7bad14e8f4e03b9ea570b3b36856f6a02ddd1b77046b70814ed807'),
            (pilot, '66356819250c3cf29735fe1024bdcf3ffe0b6a8278c3a9913a9fce8358a165f4'),
        ]:
            self.assertEqual(item['recorder_sha256'], sha256)

    def test_index_and_source_boundaries(self):
        lines = list(report(ROOT))
        remaining = next(line for line in lines if line.startswith('No retained'))
        self.assertIn('Q10.1', remaining)
        self.assertNotIn('Q06.1', remaining)
        self.assertNotIn('Q08.1', remaining)
        self.assertIn('E11/M06.1, E12/M06.1 → Q06.1 → F06', '\n'.join(lines))
        self.assertIn('Control E04/M02.1 · E13/M08.1, E14/M08.2 → Q08.1 → F08', '\n'.join(lines))
        self.assertIn('E04/M02.1, E08/M02.1 → Q02.1 → F02', '\n'.join(lines))
        for study in ('E15/M20.1 → Q20.1 → F20', 'E16/M21.1 → Q21.1 → F21',
                      'E17/M22.1 → Q22.1 → F22', 'Control E17/M22.1 · E18/M23.2 → Q23.1 → F23',
                      'Control E18/M23.2 · E19/M24.1 → Q24.1 → F24',
                      'Control E16/M21.1 · E20/M25.1 → Q25.1 → F25'):
            self.assertIn(study, '\n'.join(lines))
        for pair, tags in zip(record('E09')['pairs'], [('v0.10.1', 'v0.11.0'), ('3.2a', '3.3'),
                                                       ('3.3a', '3.4')], strict=True):
            old, new = pair['versions']
            self.assertEqual((old['tag'], new['tag']), tags)
            self.assertTrue(old['hits'] and not any(old['hits'].values()))
            self.assertEqual(old['hits'].keys(), new['hits'].keys())
            self.assertTrue(all(new['hits'].values()))
            for item in (old, new):
                self.assertIn(item['commit'], (ROOT / 'findings.md').read_text())

    def test_native_comparison_needs_the_same_build_and_config(self):
        native, ink = record('E17'), record('E18')
        for changed in (dict(ink, config='default'), dict(ink, gui_sha256='another nightly'),
                        dict(ink, child=dict(ink['child'], version=native['runs'][0]['child']['version']))):
            with self.assertRaisesRegex(ValueError, 'controls differ'):
                list(field_comparison(native, changed))

    def test_caller_links_resolve_to_recorded_revisions(self):
        survey = (ROOT.parent / 'design-docs/01-current-practice.md').read_text()
        sources = record('E10')['sources']
        self.assertEqual(len(sources), 34)
        self.assertEqual(len({item['repo'] for item in sources}), 21)
        for item in sources:
            self.assertIn('https://github.com/{repo}/blob/{commit}/{path}'.format(**item), survey)
            self.assertRegex(item['sha256'], '^[a-f0-9]{64}$')

    def test_missing_input_and_supersession(self):
        # [LAW:verifiable-goals] Synthetic interpretations apply to the same bytes.
        index = {'broad': (['Q01.1'], ['E01'], 'theme defaults'),
                 'scoped': (['Q01.1'], ['E01'], 'pane sample')}
        def exercise(records, changes):
            return list(trace(index, records, {'Q01.1'}, {'M01.1'}, set(index), changes, {}))

        records = {'E01': record('E01')}
        self.assertIn('Superseded by scoped. Recheck theme defaults',
                      exercise(records, {'broad': 'scoped'})[0])
        with self.assertRaises(KeyError):
            exercise({}, {})
        with self.assertRaises(ValueError):
            exercise(records, {'broad': 'missing'})
        with self.assertRaises(ValueError):
            exercise({'E01': dict(records['E01'], method='M01.9')}, {})

    def test_unobserved_and_negative_are_distinct(self):
        self.assertEqual(activation(None), 'unobserved')
        row = record('E08')['rows'][1]
        self.assertEqual(activation(row), '0/5 exact, 0 other')
        row['activations'][-1] = ['https://example.org']
        with self.assertRaises(ValueError):
            activation(row)

    def test_elapsed_windows_and_cleanup(self):
        cases = record('E06')['cases']
        self.assertEqual(len(cases), 4)
        for case in cases:
            self.assertTrue(case['setup']['cleanup_verified'])
            self.assertTrue(case['child']['restored'])
            self.assertTrue(case['child']['tty_pair'])
            self.assertEqual(len(case['child']['probes']), 9)
            for probe in case['child']['probes']:
                self.assertEqual(probe['window_ms'], 150)
                self.assertGreaterEqual(probe['elapsed_ns'], 150_000_000)
                self.assertEqual(probe['received_bytes'], len(bytes.fromhex(probe['reply_hex'])))
