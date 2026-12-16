"""M29.1. Derive published points from each historical comparison without importing the package."""
import re

from claim_sources import build, evidence, LINUX_PATHS
from foundations.builds import read as envelopes, read_native
from guard import source
from identity_read import compare_row
from link_records import HERE, ROOT, digest, link_cells, require, vte
from sources import PAIRS
from tmux_grid_read import read as grid

URI = b'https://synthetic.invalid/id'


def point(source_id, method, product, version, feature, supported, suffix='', **conditions):
    finding, question = {'E09': ('F07', 'Q07.1'), 'E85c': ('F86', 'Q07.1'),
                         'E86b': ('F87', 'Q02.1')}.get(source_id, ('F33', 'Q07.1'))
    rule = '/'.join(filter(None, [product, version, feature, suffix]))
    return dict(id=rule, product=product, version=version, feature=feature, supported=supported,
                citation=dict(finding=finding, question=question, method=method, evidence=source_id),
                conditions=conditions)


def tags(data):
    require(data['recorder_sha256'] == digest(ROOT/'sources.py'), 'source reader')
    features = ['osc8.parser', 'passthrough.option', 'hyperlinks.registered']
    for record, (repo, path, versions, anchor, markers), feature in zip(data['pairs'], PAIRS, features, strict=True):
        require((record['repo'], record['path'], record['anchor']) == (repo, path, anchor), 'file or anchor')
        for version, item in zip(versions, record['versions'], strict=True):
            hits = item['hits']
            require(item['tag'] == version and set(hits) == set(markers) and
                    all(line > item['anchor_line'] for lines in hits.values() for line in lines) and
                    (all(hits.values()) or not any(hits.values())), 'incomplete source markers')
            yield point('E09', 'M07.1', repo.split('/')[0], version.lstrip('v'), feature, all(hits.values()))


def compiled(tags, guard):
    url, item = source(tags)
    require(guard['url'] == url and guard['recorder'] == digest(HERE/'guard.py') and
            guard['blob'] == item['blob'] and guard['sha256'] == item['sha256'], 'guard provenance')
    *predicate, definition, close = guard['lines']
    condition = ' '.join(' '.join(predicate).replace('\\', '').split())
    require(condition == '#if defined (__OpenBSD__) || (defined(NCURSES_VERSION_MAJOR) && '
            '(NCURSES_VERSION_MAJOR > 5 || (NCURSES_VERSION_MAJOR == 5 && NCURSES_VERSION_MINOR > 8)))'
            and '*:Hls=' in definition and close == '#endif', 'unrecognized Hls definition or guard')
    for platform in ('openbsd', 'ncurses>5.8', 'other'):
        yield point('E09', 'M07.1', 'tmux', item['tag'], 'hls.compiled',
                    platform in ('openbsd', 'ncurses>5.8'), platform, platform=platform)


def link_result(value, *, linked, plain):
    # [LAW:domain-language] A partial or misdirected link contradicts both exact observations.
    if value == linked:
        return True
    if value == plain:
        return False
    return 'contrary'


def cells(data):
    spans = link_cells(data)
    expected = {col: ('sample', URI.decode()) for col in range(2, 7)}
    for run in data['runs']:
        _, revision = run['version'].split(' ', 1)
        yield point('E28b', 'M07.3', 'alacritty', revision.split()[0], 'osc8.cells',
                    link_result(spans[revision], linked=expected, plain={}),
                    binary=run['binary_sha256'], profile='M07.3')


# [LAW:behavior-not-structure] Read the received URI independently from the recorded verdict.
# Only the recorded reset, cursor and mode changes may intervene before the plain control.
MODES = rb'(?:\x1b\(B|\x1b\[\??[0-9;]*[hlmHr])*'
# [LAW:parse-dont-validate] The ASCII fixture uses ST. BEL would end the OSC before the label.
LABEL = rb'\x1b\]8;([!-:<-~]*);([!-~]+)\x1b\\LINK\x1b\]8;;\x1b\\'


def destination(raw, native=False):
    plain = b'LINK' if native else b''
    if raw == plain+b' SAFE_CONTROL\r\n':
        return None
    gap = b'' if native else MODES
    match = re.fullmatch(LABEL+gap+rb' SAFE_CONTROL\r\n'+gap, raw)
    require(match is not None, 'invalid label or adjacent control')
    require(bool(re.fullmatch(rb'id=[^;]+', match[1])) if native else not match[1], 'link parameters')
    return match[2]


def passthrough(data):
    errors = envelopes.validate(data, envelopes.COLLECTOR.read_bytes())
    require(not errors, str(errors))
    descriptions = {}
    for row in data['cases']:
        version = row['version'].removeprefix('tmux ')
        facts = dict(binary=row['binary_sha256'], profile='M07.2')
        signature = row['terminfo_sha256'], row['terminfo_extensions']['Hls']
        require(descriptions.setdefault(version, signature) == signature, 'description disagreement')
        uri = destination(bytes.fromhex(row['output_hex']))
        delivered = link_result(uri, linked=URI, plain=None)
        yield point('E28', 'M07.2', 'tmux', version, 'passthrough.delivery', delivered,
                    row['setting'], setting=row['setting'], **facts)
    for version, (_, present) in descriptions.items():
        binary, = {row['binary_sha256'] for row in data['cases'] if row['version'] == 'tmux '+version}
        yield point('E28', 'M07.2', 'tmux', version, 'description.hls', present, binary=binary, profile='M07.2')


def native(data):
    errors, accepted, excluded = read_native.validate(data)
    require(not errors and excluded == [('3.3a', 'hyperlinks')], 'native controls '+str(errors))
    for row in data['cases']:
        version = row['version'].removeprefix('tmux ')
        request = row['feature_requested']
        if (version, request) in excluded:
            continue
        active = 'hyperlinks' in row['observed_client_features']
        uri = destination(bytes.fromhex(row['output_hex']), native=True)
        result = link_result(uri, linked=URI, plain=None)
        require((version, request, uri == URI) in accepted, 'scope disagrees with native reader')
        yield point('E28c', 'M07.4', 'tmux', version, 'native.delivery', result, str(active).lower(),
                    binary=row['binary_sha256'], profile='M07.4', featureActive=active, request=request)


def per_client(data):
    for row, observation in zip(data['rows'], grid(data), strict=True):
        # [LAW:domain-language] A linked plain control spoils the comparison. Each row has its own destination.
        require(observation['scope_intact'], 'grid control outside label')
        active = 'hyperlinks' in row['before']['client'].split('|')[3].split(',')
        yield point('E86b', 'M02.3', 'tmux', data['version'].removeprefix('tmux '), 'native.delivery',
                    link_result(observation['native'], linked='linked', plain='plain'),
                    row['setting']+'/'+str(active).lower(),
                    setting=row['setting'], binary=data['binary'], profile='M02.3',
                    featureActive=active, request=row['request'] or 'default')


def widget(installed, host, version):
    path = LINUX_PATHS[version]
    require(installed['controls'][path] == digest(ROOT/path), 'VTE source')
    frame, retained = vte(host, ROOT/path, version)
    treatment = dict(frame=frame, responder=0)
    sample, = [row for row in installed['rows'] if row['request'] == treatment]
    require(compare_row(sample, version, treatment, 'supported', ('vte', version, 'injected', 'F86')),
            'VTE responder')
    yield point('E85c', 'M07.5b', 'vte', version, 'osc8.parser', retained)


# Each comparison produces the claims in one source family, including the full condition tuple.
def comparisons():
    yield [evidence('E09')], tags
    yield [evidence('E09'), evidence('E88')], compiled
    yield [build('E28b'), build('E28e')], lambda a, b: repeated(cells, a, b)
    yield [build('E28'), build('E28d')], lambda a, b: repeated(passthrough, a, b)
    yield [build('E28c')], native
    yield [evidence('E86b')], per_client
    for version, path in LINUX_PATHS.items():
        yield [evidence('E85c'), path], lambda caller, host, version=version: widget(caller, host, version)


def repeated(reader, original, repeat):
    # [LAW:verifiable-goals] A3 holds the release archives and description fixed across repeats.
    if reader is cells:
        def controls(data):
            return data['config'], [(r['image_sha256'], r['child']) for r in data['runs']]
    else:
        def controls(data):
            sources = data['provenance']
            return ([sources['tmux_'+v+'_tar_sha256'] for v in ('3.2a', '3.3')],
                    {r['version']: r['terminfo_sha256'] for r in data['cases']})
    require(controls(original) == controls(repeat), 'replication controls')
    first = list(reader(original))
    require(first == list(reader(repeat)), 'replication disagrees')
    return first
