"""Independent controls shared by the installed hyperlink comparisons."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
from diagnostics_read import require, same_json
from foundations.linux.read import check_record
from foundations.builds.read import link_cells


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


# [LAW:single-enforcer] Bind each comparison to the inputs and instruments that produced it.
def installed(record, question, method, caller, files, version, study, *, original_caller=None):
    require((record['question'], record['method']) == (question, method), 'registration')
    require(record['node'].startswith('v26.') and record['package'] == version and
            re.fullmatch('[0-9a-f]{64}', record['sha256']) and record['python'] and record['system'] and
            record['utc'].endswith('+00:00'), 'provenance')
    receipt = (HERE/study).read_text()
    require(any(line.startswith(f"Node {record['node']} passed") and
                f"The {version} archive SHA-256 was `{record['sha256']}`" in line
                for line in receipt.splitlines()), 'package receipt')
    require(record['recorder'] == digest(HERE/(caller+'.py')) and
            record['caller'] == (original_caller or digest(HERE/(caller+'.mjs'))), 'instrument changed')
    require(same_json(record['exit'], 0) and not record['diagnostics'], 'caller exit')
    raw = {p: (ROOT/p).read_bytes() for p in files}
    require(record['controls'] == {p: sha256(b).hexdigest() for p, b in raw.items()}, 'input changed')
    return [json.loads(b) for b in raw.values()]


def vte(record, path, engine):
    checks = {r['case']: r for r in check_record(record, path)}
    for case in ['gnome-terminal-direct', 'vte-policy']:
        require(not checks[case].get('not_attempted') and not checks[case]['problems'], case)
    direct, = [r for r in record['runs'] if r['case'] == 'gnome-terminal-direct']
    query = direct['probe']['queries']['terminal_version']
    version = record['application_versions']['gnome-terminal']['version_output']
    policy = record['vte_policy']
    require(f' using VTE {engine} ' in version and engine == policy['vte_library_version'], 'engine')
    major, minor, patch = map(int, engine.split('.'))
    frame = f'\x1bP>|VTE({10000*major+100*minor+patch})\x1b\\'.encode().hex()
    require(query['status'] == 'observed' and query['stimulus_hex'] == '1b5b3e71' and
            query['response_hex'] == frame, 'wire identity')
    targets = checks['vte-policy']['link_targets_by_setting']
    require(checks['vte-policy']['link_query_status_by_setting'] ==
            ['silent' if uri is None else 'observed' for uri in targets], 'query status')
    for run, uri in zip(policy['runs'], targets, strict=True):
        query = run['link_query']
        require((query['columns_sampled'], query['rows_sampled'], query['reason']) == (8, 3, None),
                'sampling window')
        samples = run['link_targets_sampled']
        require((samples[0] if samples else None) == uri, 'sample summary')
    return frame, [r['link_targets_sampled'] for r in policy['runs']] == [[], [policy['stimulus_target']]]


def alacritty(source, grids):
    pair, = [p for p in source['pairs'] if p['repo'] == 'alacritty/alacritty']
    outcomes = [link_cells(grid) for grid in grids]
    expected = {i: ('sample', 'https://synthetic.invalid/id') for i in range(2, 7)}
    for build in pair['versions']:
        label = f"{build['tag'][1:]} ({build['commit'][:7]})"
        hits = build['hits']
        require(set(hits) == {'b"8" if', 'self.handler.set_hyperlink(None)',
                              'self.handler.set_hyperlink(Some('}, 'source anchors')
        require(all(hits.values()) or not any(hits.values()), 'partial source evidence')
        supported = all(hits.values())
        yield 'alacritty '+label, supported, all(grid[label] == (expected if supported else {}) for grid in outcomes)
