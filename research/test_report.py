"""Cross-check the published corpus and rehearse a correction without editing the records."""
import json
from pathlib import Path
import re
import tempfile
import unittest

from foundations.catalogue import Study
from report import ROOT, activation, digest, field_comparison, report, trace


def record(key):
    return json.loads((ROOT / 'evidence' / (key + '.json')).read_text())


class ReportTest(unittest.TestCase):
    def test_reused_evidence_requires_its_own_registration(self):
        study = Study("model", "Q26.1", "F26", ("read.py E21.json ../host/E26.json",))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            model, host = root / "model", root / "host"
            model.mkdir()
            host.mkdir()
            (model / "read.py").touch()
            (model / "study.md").write_text("# Model\n## Q26.1\n## M26.1\n## F26\n")
            (model / "E21.json").write_text('{"question":"Q26.1","method":"M26.1"}')
            (host / "study.md").write_text("# Host\n## Q13.1\n## M13.5b\n")
            with self.assertRaises(FileNotFoundError):
                study.trace(root)
            sample = host / "E26.json"
            sample.write_text('{"question":"Q13.1","method":"M26.1"}')
            with self.assertRaisesRegex(ValueError, "Unregistered"):
                study.trace(root)
            sample.write_text('{"question":"Q13.1","method":"M13.5b"}')
            self.assertIn("host/E26/M13.5b (Q13.1)", study.trace(root))

    def test_published_instruments(self):
        tools = {'E01': 'capture.py', 'E53': 'capture.py', 'E02': 'capture.py', 'E03': 'replicate.py',
                 'E04': 'display/capture.py', 'E06': 'responders.py', 'E07': 'display/probe.mjs',
                 'E08': 'display/activate.mjs', 'E09': 'sources.py', 'E10': 'callers.py',
                 'E11': 'delivery.py', 'E14': 'clients.py', 'E15': 'npm_field.py',
                 'E16': 'fzf_field.py', 'E17': 'native.py', 'E19': 'ink_field.py',
                 'E45': 'implementation/warp/guest.py',
                 'E46f': 'implementation/desktop.py', 'E46g': 'implementation/desktop.py'}
        for key, path in tools.items():
            item = record(key)
            self.assertEqual(digest(ROOT / path), item.get('recorder_sha256') or item['instrument_sha256'], key)
        for path, expected in record('E05')['capture']['sha256'].items():
            self.assertEqual(digest(ROOT / 'detectors' / path), expected)
        self.assertEqual(digest(ROOT / 'npm-display.mjs'), record('E15')['display_sha256'])
        for key, directory in [('E17', 'keyboard'), ('E18', 'ink')]:
            for path, expected in record(key)['inputs'].items():
                self.assertEqual(digest(ROOT / directory / path), expected)

    def test_field_inputs_used_by_model_and_colour_policy(self):
        # [LAW:verifiable-goals] F26 and A5 should replay from this export without Git.
        model = json.loads((ROOT / 'foundations/model/E21.json').read_bytes())
        for key, expected in model['sources'].items():
            self.assertEqual(digest(ROOT / 'evidence' / (key + '.json')), expected, key)
        npm = json.loads((ROOT / 'implementation/npm-pairs.json').read_bytes())
        self.assertEqual(npm['sha256'], model['sources']['E15'])
        split = {key: value for key, value in record('E15')['cases'].items() if key.startswith('split/')}
        self.assertCountEqual([row['key'] for row in npm['pairs']], split.keys())
        for row in npm['pairs']:
            case = split[row['key']]
            self.assertEqual(row['request'], case['request'])
            self.assertEqual(row['exit'], case['exit'])
            for stream in ('stdout', 'stderr'):
                self.assertEqual(row[stream], case['sinks'][stream]['utf8'])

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

    def test_editor_instruments(self):
        current = ROOT / 'implementation/editor'
        for key in ('E47b', 'E47c'):
            for name, observed in record(key)['digests'].items():
                self.assertEqual(observed, digest(current / name))
        # The collector before the provider-order change is linked in B7.2 (ae4ad10).
        self.assertEqual(record('E47a')['digests'], {
            'child.py': digest(current / 'child.py'),
            'extension.cjs': '164c8ea20efa8c81ab036a1ccd042e728001ad0a4431def32c5ade9ff4698baa',
            'collect.mjs': '50879f6353c817b12b6826c8e5f81f5ff4db3bf19bc64bb9ac65b9657067dd1c',
        })

    def test_earlier_desktops(self):
        # Verified against the three collector commits linked in B7.1.
        for suffixes, expected in [
            ('ab', 'a0acbda9108cbffc1f99050743d09cb3193da10725e4f4c03d124f071f20a928'),
            ('cd', '690b1c8da2be9dc8f39e488de13d528fa8ecd6e348f42f8bdf6d3460f3da3869'),
            ('e', '6f04a77fc2fbdab10e6ae23e0a4734996cef49db8879e63dc20d6772286dcf31'),
        ]:
            for suffix in suffixes:
                self.assertEqual(record('E46' + suffix)['recorder_sha256'], expected)

    def test_index_and_source_boundaries(self):
        lines = list(report(ROOT))
        output = '\n'.join(lines)
        # [LAW:verifiable-goals] Open questions belong in the register. A published finding needs a trace.
        findings = re.findall(r'^## (F\d+)$', (ROOT / 'findings.md').read_text(), re.M)
        self.assertCountEqual(findings, re.findall(r'→ (F\d+) →', output))
        self.assertIn('Control E78/M06.5 · E80/M27.1 → Q27.1 → F81', output)
        self.assertIn('E82/M28.2, E82b/M28.2 → Q28.1 → F83', output)
        self.assertIn('E83/M28.3 → Q28.1 → F84', output)
        self.assertIn('E84/M28.4 → Q28.1 → F85', output)
        self.assertIn('E92/M30.1, E92b/M30.2, E92c/M30.3, E92d/M30.4 → Q30.1 → F90', output)
        self.assertIn('E93/M13.9, E93b/M13.9, E93c/M13.9, E93d/M13.9, E93e/M13.9, E93f/M13.9 → Q13.1 → F91', output)
        self.assertIn('E94/M13.10, E94b/M13.10b, E94c/M13.10b → Q13.1 → F92', output)
        self.assertIn('E95/M20.3, E95b/M20.3b, E95c/M20.3b, E95d/M20.3b → Q20.1 → F93', output)
        self.assertIn('E100/M03.3, E100b/M03.3b, E101/M03.3, E101b/M03.3 → Q03.1 → F95', output)
        self.assertIn('E102/M03.4, E103/M03.4, E103b/M03.4, E103c/M03.4 → Q03.1 → F96', output)
        self.assertIn('E104/M03.5, E104b/M03.5b, E105/M03.5, E105b/M03.5c, E105c/M03.5c → Q03.1 → F97', output)
        self.assertIn('E106/M31.1, E106b/M31.1b, E107/M31.1b, E107b/M31.1b → Q31.1 → F98', output)
        self.assertIn('E108/M31.2, E109/M31.2, E109b/M31.2, E109c/M31.2b, E110/M31.2, E109d/M31.2c, E109e/M31.2c, E109f/M31.2d, E110b/M31.2c → Q31.1 → F99', output)
        self.assertIn('E111/M01.3, E112/M01.3 → Q01.3 → F100', output)
        self.assertIn('E113/M18.3, E113b/M18.3 → Q18.1 → F101', output)
        self.assertIn('E114/M18.4, E115/M18.4, E115b/M18.4, E115c/M18.5 → Q18.2 → F102', output)
        self.assertIn('E116/M32.1, E116b/M32.1, E116c/M32.2, E116d/M32.1, E116e/M32.2 → Q32.1 → F103', output)
        self.assertIn('E117/M32.3, E117b/M32.4, E117c/M32.5, E118/M32.5 → Q32.1 → F104', output)
        self.assertIn('E119/M01.4, E120/M01.5, E121/M01.5, E122/M01.6, E123/M01.6, E124/M01.6, E125/M01.6, E126/M01.6, E127/M01.6 → Q01.4 → F105', output)
        self.assertIn('E96/M13.8b, E97b/M13.11b, E98/M13.11, E99/M13.11, E99b/M13.11c → Q13.1 → F94', output)
        self.assertIn('E91e/M04.4 → Q04.1 → F89', output)
        self.assertIn('E90/M29.1 → Q29.1 → F88', output)
        self.assertIn('E86b/M02.3, E87/M02.3, E87b/M02.3, E87c/M02.3 → Q02.1 → F87', output)
        self.assertIn('E85c/M07.5b, E85d/M07.5b, E85e/M07.5b, E85f/M07.5b → Q07.1 → F86', output)
        self.assertIn('Control E78/M06.5 · E81/M28.1 → Q28.1 → F82', output)
        self.assertIn('E35a/M10.1, E35b/M10.1 → Q10.1 → F40', output)
        model = next(line for line in lines if 'E21/M26.1 → Q26.1 → F26' in line)
        self.assertIn('browser/E26/M13.5b (Q13.1)', model)
        self.assertIn('clipboard/E32/M11.1 (Q11.1)', model)
        wsl = next(line for line in lines if '→ F30' in line)
        self.assertIn('linux/evidence/ubuntu-24.04/E23/M13.2 (Q13.1)', wsl)
        host_findings = [line.split('→ Q13.1 → ')[1].split()[0] for line in lines if '→ Q13.1 → ' in line]
        self.assertCountEqual(host_findings, ['F27', 'F28', 'F29', 'F30', 'F31', 'F50', 'F51', 'F52', 'F53', 'F91', 'F92', 'F94'])
        self.assertIn('E11/M06.1, E12/M06.1 → Q06.1 → F06', output)
        self.assertIn('Control E04/M02.1 · E13/M08.1, E14/M08.2 → Q08.1 → F08', output)
        self.assertIn('E04/M02.1, E08/M02.1 → Q02.1 → F02', output)
        for study in ('E15/M20.1 → Q20.1 → F20', 'E16/M21.1 → Q21.1 → F21',
                      'E17/M22.1 → Q22.1 → F22', 'Control E17/M22.1 · E18/M23.2 → Q23.1 → F23',
                      'Control E18/M23.2 · E19/M24.1 → Q24.1 → F24',
                      'Control E16/M21.1 · E20/M25.1 → Q25.1 → F25'):
            self.assertIn(study, output)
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
        native, ink, echo = record('E17'), record('E18'), record('E19')
        for changed in (dict(ink, config='default'), dict(ink, gui_sha256='another nightly'),
                        dict(ink, child=dict(ink['child'], version=native['runs'][0]['child']['version']))):
            with self.assertRaisesRegex(ValueError, 'controls differ'):
                list(field_comparison(native, changed, echo))

    def test_echo_contrast_needs_the_same_application_and_child_terminal(self):
        native, ink, echo = record('E17'), record('E18'), record('E19')
        for changed in (dict(echo, node='different runtime'),
                        dict(echo, child=dict(echo['child'], version='different build')),
                        dict(echo, child=dict(echo['child'], term='dumb'))):
            with self.assertRaisesRegex(ValueError, 'Echo contrast'):
                list(field_comparison(native, ink, changed))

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
        self.assertEqual(list(trace({}, {}, {'Q01.1'}, set(), set(), {}, {})),
                         ['No retained comparison yet · Q01.1'])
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
