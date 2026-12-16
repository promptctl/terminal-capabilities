import assert from 'node:assert/strict'
import test from 'node:test'
import {catalogue, parseVersion} from 'terminal-capabilities'
import {record} from './records.mjs'

const facts = catalogue()
const builds = id => record('foundations/builds/' + id + '.json')
const verdict = positive => positive ? 'supported' : 'unsupported'

test('E09 • source boundaries establish exactly the claims found on either side', () => {
  const features = ['osc8.parser', 'passthrough.option', 'hyperlinks.registered']
  for (const [index, pair] of record('evidence/E09.json').pairs.entries()) {
    for (const point of pair.versions) {
      const subject = {product: pair.repo.split('/')[1], version: point.tag.replace(/^v/, '')}
      const result = facts.lookup(subject, features[index])
      assert.equal(result.support, verdict(Object.values(point.hits).every(lines => lines.length)))
      assert.deepEqual(result.matches[0].citation, {question: 'Q07.1', method: 'M07.1', finding: 'F07', evidence: 'E09'})
    }
  }
  const registered = {product: 'tmux', version: '3.4'}
  assert.equal(facts.lookup(registered, 'hls.compiled').support, 'unknown')
  for (const platform of ['openbsd', 'ncurses>5.8', 'other']) {
    assert.equal(facts.lookup({...registered, platform}, 'hls.compiled').support, verdict(platform !== 'other'))
  }
  assert.equal(facts.lookup(registered, 'native.delivery').support, 'unknown')
})

test('F33 • compare wrapped delivery to original and fresh PTY frames independently of the option', () => {
  for (const id of ['E28', 'E28d']) {
    const data = builds(id)
    assert.equal(data.cases.length, 5)
    for (const row of data.cases) {
      const subject = {product: 'tmux', version: row.label, binary: row.binary_sha256, profile: data.method}
      const output = Buffer.from(row.output_hex, 'hex').toString()
      assert.ok(output.includes('SAFE_CONTROL') && row.fixture_termios_restored && row.server_cleaned)
      const delivered = output.includes('\x1b]8;;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\')
      assert.equal(facts.lookup({...subject, setting: row.setting}, 'passthrough.delivery').support, verdict(delivered))
      assert.equal(facts.lookup(subject, 'description.hls').support, verdict(row.terminfo_extensions.Hls))
      assert.equal(facts.lookup(subject, 'passthrough.delivery').support, 'unknown')
      assert.equal(facts.lookup(subject, 'native.delivery').support, 'unknown')
    }
  }
})

test('E28c • requested but unapplied feature is excluded, even when the payload is absent', () => {
  const data = builds('E28c')
  for (const row of data.cases) {
    const subject = {product: 'tmux', version: row.label, binary: row.binary_sha256, profile: data.method,
      request: row.feature_requested, featureActive: row.observed_client_features.includes('hyperlinks')}
    const result = facts.lookup(subject, 'native.delivery')
    assert.equal(result.support, row.delivery_eligible ? verdict(row.osc8_delivered) : 'unknown')
    assert.equal(facts.lookup(subject, 'osc8.activation').support, 'unknown')
  }
})

test('E28b and E28e • inspect every sampled cell, including all unlinked neighbours', () => {
  for (const id of ['E28b', 'E28e']) {
    const data = builds(id)
    for (const run of data.runs) {
      assert.deepEqual([run.columns, run.lines, run.child.term], [40, 8, 'xterm-256color'])
      assert.equal(run.recording_hex, data.source_hex)
      const subject = {product: 'alacritty', version: run.version.split(' ')[1], binary: run.binary_sha256, profile: data.method}
      const row = run.rows[0]
      assert.equal(row.map(c => c.c).join(''), '[there] [there]')
      const linked = row.map(c => c.extra?.hyperlink?.inner)
      assert.deepEqual(linked, row.map((_, i) => run === data.runs[1] && i >= 1 && i <= 5
        ? {id: 'sample', uri: 'https://synthetic.invalid/id'} : undefined))
      assert.equal(facts.lookup(subject, 'osc8.cells').support, verdict(linked.some(Boolean)))
      assert.equal(facts.lookup({...subject, binary: 'different'}, 'osc8.cells').support, 'unknown')
      assert.equal(facts.lookup(subject, 'osc8.activation').support, 'unknown')
    }
  }
})

const citation = {question: 'host/q', method: 'host/m', evidence: 'host/run', finding: 'host/f'}
const rule = {id: 'host/vte', feature: 'osc8.parser', product: 'vte', version: '5000', supported: true, finding: citation.finding}
const scope = {target: 'stderr', generation: 1, recipient: 'surface'}
const extend = (...rules) => catalogue({rules, findings: [citation]})

test('exact product identities retain raw tokens and omit unmeasured points', () => {
  const samples = record('evidence/E05.json').rows.map(r => r.env.VTE_VERSION).filter(Boolean)
  assert.deepEqual(samples, ['5000', '0.50.0'])
  for (const raw of samples) {
    assert.deepEqual(parseVersion('vte', raw), {product: 'vte', raw, exact: '0.50.0'})
    assert.equal(extend(rule).lookup({product: 'vte', version: raw}, rule.feature).support, 'supported')
  }
  for (const row of record('foundations/model/E21.json').slices.E17) {
    const token = row.build.split(' ')[1]
    assert.equal(parseVersion('wezterm', token).exact, token)
    assert.equal(parseVersion('wezterm', token.slice(0, 8)).exact, undefined)
  }
  const point = {scope, product: 'alacritty', version: '0.11.0'}
  for (const change of [{variant: 'fork'}, {variant: 'backport'}, {variant: 'unknown'},
    {version: '0.10.2'}, {version: '0.11.1'}, {version: '0.11.0-custom'}, {version: undefined}]) {
    assert.equal(facts.lookup({...point, ...change}, rule.feature).support, 'unknown')
  }
  const direct = {subject: point, source: 'host/replay', feature: rule.feature, support: 'unsupported'}
  assert.throws(() => facts.lookup(point, rule.feature, {...direct, support: 'suported'}), /scoped/)
  assert.equal(facts.lookup(point, rule.feature, {...direct, support: "unknown"}).support, "supported")
  const contrary = facts.lookup(point, rule.feature, direct)
  for (const change of [{version: '0.10.1'}, {scope: {...scope, generation: 0}}, {variant: 'fork'}]) {
    assert.throws(() => facts.lookup({...point, ...change}, rule.feature, direct), /scoped/)
  }
  assert.throws(() => facts.lookup(point, 'osc8.cells', direct), /scoped/)
  assert.equal(contrary.support, 'unsupported')
  assert.equal(contrary.inferred, 'supported')
  assert.equal(contrary.disagreement, true)
})

test('reject ambiguous extensions and trace withdrawal without rewriting the measurement', () => {
  assert.throws(() => extend({...rule, finding: 'unregistered'}), /Missing source/)
  assert.throws(() => catalogue({rules: [rule], findings: [{...citation, evidence: ''}]}), /sourced/)
  assert.throws(() => extend(rule, rule), /Duplicate/)
  assert.throws(() => extend(rule, {...rule, version: '0.50.0', id: 'other', supported: false,
    conditions: {profile: 'host'}}), /overlap/)
  const measured = facts.rulesFor('F33')
  const withdrawn = catalogue(undefined, ['F33'])
  assert.ok(measured.length > 0)
  assert.deepEqual(withdrawn.rulesFor('F33'), measured)
  for (const entry of measured) {
    const subject = {...entry, ...entry.conditions, scope}
    assert.equal(facts.lookup(subject, entry.feature).support, verdict(entry.supported))
    assert.equal(withdrawn.lookup(subject, entry.feature).support, 'unknown')
    assert.equal(withdrawn.lookup(subject, entry.feature, {subject, feature: entry.feature, source: 'host', support: 'supported'}).support, 'supported')
    assert.equal(builds(entry.citation.evidence).method, entry.citation.method)
  }
})

test('M29.1 • every point can be withdrawn independently without erasing the original reading', () => {
  const published = ['F07', 'F33', 'F86', 'F87'].flatMap(facts.rulesFor)
  for (const point of published) {
    const selector = {rule: point.id}
    const updated = catalogue(undefined, [selector])
    selector.rule = 'changed'
    assert.deepEqual(updated.rulesFor(point.citation.finding), facts.rulesFor(point.citation.finding))
    for (const candidate of published) {
      const subject = {...candidate, ...candidate.conditions, scope}
      const actual = updated.lookup(subject, candidate.feature)
      const original = facts.lookup(subject, candidate.feature)
      if (candidate !== point) {
        assert.deepEqual(actual, original)
        continue
      }
      assert.equal(original.support, verdict(candidate.supported))
      assert.equal(actual.support, 'unknown')
      assert.deepEqual(actual.withdrawn, [{origin: 'published', id: point.id, citation: point.citation}])
      assert.throws(() => { actual.withdrawn[0].id = 'changed' }, TypeError)
      const direct = updated.lookup(subject, candidate.feature,
        {subject, feature: candidate.feature, source: 'direct', support: 'supported'})
      assert.equal(direct.support, 'supported')
      assert.deepEqual(direct.withdrawn, actual.withdrawn)
    }
  }
})

test('M29.1 • caller IDs remain private and a corroborating rule still counts', () => {
  const extension = {findings: [citation], rules: [rule, {...rule, id: 'other'}]}
  const corrected = catalogue(extension, ['F07', {rule: rule.id}])
  const result = corrected.lookup(rule, rule.feature)
  assert.deepEqual(result.withdrawn, [{origin: 'caller', index: 0}])
  assert.equal(result.support, 'supported')
  assert.equal(result.matches[0].id, 'other')
  assert.throws(() => catalogue(extension, [{rule: 'missing'}]), /Unknown rule/)
  assert.throws(() => catalogue(undefined, 'F07'), /array/)
  assert.throws(() => catalogue(undefined, ['alacritty/0.11.0/osc8.parser']), /Unknown finding/)
})

test('a changing option readback cannot mix active and withdrawn settings', () => {
  const id = 'tmux/3.8a/passthrough.delivery/on'
  const point = facts.rulesFor('F33').find(p => p.id === id)
  let reads = 0
  const subject = {...point, ...point.conditions, scope, get setting() { return reads++ ? 'off' : 'on' }}
  const result = catalogue(undefined, [{rule: id}]).lookup(subject, point.feature,
    {subject, feature: point.feature, source: 'host', support: 'unknown'})
  assert.equal(reads, 1)
  assert.equal(result.withdrawn[0].id, id)
  assert.equal(result.support, 'unknown')
})

test('an extension keeps the same finding from registration through withdrawal', () => {
  let reads = 0
  const source = {...citation, get finding() { return reads++ ? 'F07' : citation.finding }}
  const corrected = catalogue({rules: [rule], findings: [source]}, [citation.finding])
  assert.equal(reads, 1)
  assert.deepEqual(corrected.rulesFor('F07'), facts.rulesFor('F07'))
  assert.deepEqual(corrected.lookup(rule, rule.feature).withdrawn, [{origin: 'caller', index: 0}])
})
