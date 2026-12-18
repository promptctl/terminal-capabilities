import assert from 'node:assert/strict'
import test from 'node:test'
import {catalogue, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'stderr', generation: 7, recipient: 'display'}
const support = {scope, operation: 'hyperlink', source: 'widget', when: 'before', kind: 'support', value: true}
const widget = {output: {kind: 'browser'}, scope}
const link = 'hyperlink'

test('the decision, original rule and rejected alternatives stay available through multiple corrections', () => {
  let reads = 0
  const output = {get isTTY() { reads++; return true }}
  let calls = 0
  const target = {...widget, output, build: {product: 'alacritty', version: '0.11.0'},
    resolveColour() { calls++; return 'never' },
    observations: [{...support, value: false}, {...support, scope: {...scope, generation: 6}},
      {...support, scope: {...scope, target: 'stdout'}}, {...support, operation: 'glyph'}]}
  const first = snapshot(target)
  const before = first.explain(link)
  assert.equal(before.advice, first.check(link))
  assert.equal(before.advice.action.kind, 'fallback')
  assert.equal(before.scope.target, 'stderr')
  assert.equal(before.scope.generation, 7)
  assert.equal(before.parser.version, '0.11.0')
  assert.equal(before.parser.rules[0].citation.finding, 'F07')
  assert.equal(before.parser.inferred, 'supported')
  assert.equal(before.observedSupport, 'unsupported')
  assert.equal(before.parser.disposition, 'superseded')
  assert.deepEqual(before.discarded, [1, 2, 3])
  assert.deepEqual(before.evidence.map(e => e.disposition),
    ['applicable', 'other-generation', 'other-target', 'other-operation'])
  const next = first.correct(0, {...support, source: 'host'})
  const fixed = next.explain(link)
  assert.equal(fixed.original, before.advice)
  assert.equal(fixed.parser.disposition, 'corroborated')
  assert.equal(fixed.advice, next.check(link))
  assert.equal(fixed.advice.action.kind, 'use')
  assert.equal(fixed.corrections[0].previous.value, false)
  assert.equal(fixed.corrections[0].replacement.source, 'host')
  assert.deepEqual(first.explain(link), before)
  const twice = next.correct(0, {...support, value: false}).explain(link)
  assert.equal(twice.original, before.advice)
  assert.equal(twice.corrections.length, 2)
  assert.equal(reads, 1)
  assert.equal(calls, 1)
  assert.throws(() => { fixed.corrections[0].previous.value = true }, TypeError)
  for (const index of [-1, 1, 2, 9]) assert.throws(() => first.correct(index, support), /current observation/)
  assert.throws(() => first.correct(0, {...support, operation: 'motion'}), /preserve/)
  assert.throws(() => first.correct(0, {...support, scope: {...scope, generation: 8}}), /preserve/)
})

test('a contradictory declaration, explicit force and known denial each remain visible', () => {
  const deny = {...support, kind: 'permission', value: 'deny'}
  const view = snapshot({...widget, links: 'always', path: {blockedAt: 2},
    observations: [support, {...support, value: false}, deny]})
  const trace = view.explain(link)
  assert.equal(trace.advice.support, 'conflict')
  assert.equal(trace.advice.preference, 'always')
  assert.equal(trace.path.blockedAt, 2)
  assert.ok(trace.advice.reasons.some(r => r.rule === 'path.blocked'))
  assert.deepEqual(trace.advice.reasons.find(r => r.rule === 'permission.denied').evidence, [2])
  assert.throws(() => view.correct(2, {...deny, value: 'allow'}), /denied/)
  const denied = snapshot({...widget, links: 'always', observations: [support, deny]}).explain(link)
  assert.equal(denied.advice.action.cause, 'permission.denied')
  assert.ok(!('route' in denied.advice.action))
  const forced = snapshot({...widget, path: 'unknown', links: 'always'}).explain(link)
  assert.equal(forced.advice.action.forced, true)
  assert.equal(forced.advice.support, 'unknown')
  assert.deepEqual(forced.after, [])
  assert.equal(forced.path, 'unknown')
})

test('F31 and F37 • changing the embedder cannot rewrite prior activation or another grant', () => {
  const row = record('foundations/browser/E26.json').cases.find(r =>
    r.route === 'direct' && !r.active && r.history === 'reuse')
  const writes = record('foundations/clipboard/E32.json').results.filter(r => r.operation === 'write')
  const both = writes.find(r => r.policy === 'both')
  const read = writes.find(r => r.policy === 'read-only')
  assert.deepEqual(both.responses, read.responses)
  assert.deepEqual([both.provider, read.provider], ['updated', 'unchanged'])
  const activation = {...support, when: 'after', kind: 'effect',
    value: row.clicks[1][1][0].accepted ? 'succeeded' : 'failed'}
  const other = {...scope, recipient: 'clipboard'}
  const grant = {...support, operation: 'clipboard.write', scope: other, source: 'provider',
    kind: 'permission', value: both.events[0][2] === 'allowed' ? 'allow' : 'deny'}
  const first = snapshot({...widget, observations: [{...support, value: row.active}, activation, grant]})
  const later = first.correct(0, support)
  assert.deepEqual(later.input.observations.slice(1), first.input.observations.slice(1))
  const trace = later.explain(link)
  assert.deepEqual(trace.after, [1])
  assert.equal(trace.evidence[1].value, 'succeeded')
  assert.equal(trace.evidence[2].disposition, 'other-recipient')
  assert.equal(trace.evidence[2].value, 'allow')
  assert.throws(() => later.correct(1, support), /preserve/)
  assert.throws(() => later.correct(2, grant), /current observation/)
})

test('F34 • explicit and suppressed preferences explain a decision without changing support', () => {
  const pick = record('foundations/policy/E29.json').interactive.find(r => r.name === 'default-zero')
  const view = snapshot({output: {isTTY: true}, depth: 'rgb', colour: {source: 'flag', value: 'auto'},
    env: {NO_COLOR: pick.settings.NO_COLOR, CLICOLOR: '', FORCE_COLOR: '2'}})
  for (const op of [link, 'colour', 'motion', 'input.raw', 'glyph']) {
    const report = view.explain(op)
    assert.equal(report.advice, view.check(op))
    assert.equal(report.original, report.advice)
  }
  const trace = view.explain('colour')
  assert.equal(trace.advice.action.encoding, 'rgb')
  assert.equal(trace.advice.source, 'flag')
  assert.deepEqual(trace.conventions, {NO_COLOR: '0', CLICOLOR: 'empty', FORCE_COLOR: '2', CLICOLOR_FORCE: 'absent'})
  assert.ok(trace.advice.reasons.some(r => r.rule === 'suppressed.NO_COLOR'))
})

test('diagnostic serialization emits only known fields, never raw labels, event data or arbitrary rule names', t => {
  const secrets = ['session-private', 'https://private.invalid/path', 'clipboard-private', 'typed-private', 'env-private']
  const [session, url, clipboard, key, other] = secrets
  const citation = {finding: session, question: clipboard, evidence: url, method: key}
  const rules = catalogue({findings: [citation], rules: [{id: url, finding: session, product: 'xterm.js',
    version: '6.0.0', feature: 'osc8.parser', supported: true}]})
  const hidden = {target: url, generation: 9, recipient: session}
  const target = {scope: hidden, path: 'unknown', links: 'always', build: {product: 'xterm.js', version: '6.0.0', binary: other},
    env: {TMUX: session, STY: session, TERM: url, SECRET: other, NO_COLOR: key, FORCE_COLOR: clipboard},
    observations: [{...support, scope: hidden, payload: clipboard, keys: key}], output: {kind: 'browser'}}
  const network = t.mock.method(globalThis, 'fetch', () => assert.fail('unexpected network access'))
  const original = snapshot(target, rules)
  const revised = original.correct(0, {...support, scope: hidden, value: false, url})
  const trace = revised.explain(link)
  assert.deepEqual(trace.parser.rules, [
    {origin: 'published', id: 'xterm.js/6.0.0/osc8.parser',
      citation: {finding: 'F97', question: 'Q03.1', method: 'M03.5', evidence: 'E104'}},
    {origin: 'caller', index: 0}
  ])
  const invalid = snapshot({...target, build: {product: 'xterm.js', version: url}}).explain(link)
  assert.equal(invalid.parser.version, 'unknown')
  const serialized = JSON.stringify([original, revised, trace, revised.explain('colour'), invalid])
  for (const secret of secrets) assert.ok(!serialized.includes(secret))
  assert.equal(network.mock.callCount(), 0)
})

test('E80 • the enabling observation stays visible on both sides of a fallback correction', () => {
  const {target} = record('evidence/E80.json').rows[0]
  const op = 'underline.curly'
  const first = snapshot(target)
  const claim = target.observations[1]
  const before = first.explain(op)
  assert.equal(before.observedSupport, 'unknown')
  assert.deepEqual(before.discarded, [0, 2])
  assert.deepEqual(before.before, [1])
  assert.equal(before.advice.action.text, claim.operation)
  const revised = first.correctFor(op, 1, {...claim, value: false})
  const after = revised.explain(op)
  assert.equal(after.advice.action.text, 'plain')
  assert.equal(after.advice, revised.check(op))
  assert.equal(after.original, before.advice)
  assert.equal(after.corrections[0].previous.value, true)
  assert.equal(after.corrections[0].replacement.value, false)
  const single = after.related.find(item => item.operation === claim.operation)
  assert.equal(single.usable, false)
  assert.deepEqual(single.reasons[0].evidence, [1])
  assert.deepEqual(first.explain(op), before)
  assert.throws(() => { single.before[0] = 0 }, TypeError)
  assert.doesNotMatch(JSON.stringify([before, after]), /private-/)
  assert.throws(() => first.correctFor(op, 0, target.observations[0]), /applicable/)
  const restored = revised.correctFor(op, 1, claim).explain(op)
  assert.equal(restored.corrections.length, 2)
  assert.equal(restored.original, before.advice)
  assert.equal(restored.advice.action.text, 'underline.single')
})

test('skipped alternatives are unrelated even when the separate decision succeeded', () => {
  const curly = 'underline.curly'
  const text = {...support, operation: 'text'}
  const single = {...support, operation: 'underline.single'}
  const view = snapshot({...widget, depth: 'rgb', observations: [text, single, {...support, operation: curly}]})
  assert.deepEqual(view.explain(curly).before, [0, 2])
  assert.throws(() => view.correctFor(curly, 1, single), /applicable/)
  assert.throws(() => view.correctFor('underline.reset', 0, text), /applicable/)
  assert.equal(view.correctFor('colour', 0, {...text, value: false}).check('colour').action.text, 'reroute')
  const blocked = view.correctFor(curly, 0, {...text, value: false})
  assert.equal(blocked.check(curly).action.text, 'reroute')
  assert.throws(() => blocked.correctFor(curly, 1, single), /applicable/)
  const fallback = snapshot({...widget, colour: {source: 'call', value: 'never'}, depth: 'rgb', observations: [text]})
  assert.equal(fallback.correctFor('colour', 0, {...text, value: false}).check('colour').action.text, 'reroute')
})

test('a rejected raw request includes line access only while considering a cooked callback', () => {
  const op = 'input.raw'
  const raw = {...support, operation: op}
  const line = {...support, operation: 'input.line'}
  const grant = {...line, kind: 'permission', value: 'allow'}
  const effect = {...line, kind: 'effect', when: 'after', value: 'succeeded'}
  const observations = [raw, line, grant, effect, {...line, scope: {...scope, generation: 2}}]
  const view = snapshot({...widget, observations})
  assert.equal(view.check(op).action.text, 'cooked')
  assert.deepEqual(view.explain(op).after, [3])
  assert.deepEqual(view.explain(op).discarded, [4])
  for (const index of [3, 4]) assert.throws(() => view.correctFor(op, index, line), /applicable/)
  const denied = view.correctFor(op, 2, {...grant, value: 'deny'})
  assert.equal(denied.check(op).action.text, 'unavailable')
  assert.throws(() => denied.correctFor(op, 2, grant), /denied/)
  assert.throws(() => view.correctFor(op, 1, raw), /preserve/)
  const available = snapshot({...widget, observations: [...observations, {...grant, operation: op}]})
  assert.equal(available.check(op).action.kind, 'use')
  assert.deepEqual(available.explain(op).related, [])
  assert.throws(() => available.correctFor(op, 1, line), /applicable/)
})

test('past corrections remain auditable when a later change bypasses the alternative', () => {
  const curly = {...support, operation: 'underline.curly', value: false}
  const single = {...support, operation: 'underline.single'}
  const op = curly.operation
  const view = snapshot({...widget, observations: [curly, single]})
  const plain = view.correctFor(op, 1, {...single, value: false})
  const direct = plain.correctFor(op, 0, {...curly, value: true})
  const report = direct.explain(op)
  assert.equal(report.original.action.text, 'underline.single')
  assert.equal(report.advice.action.kind, 'use')
  assert.deepEqual(report.corrections.map(c => c.previous.index), [1, 0])
  assert.deepEqual(report.discarded, [1])
  assert.equal(report.corrections[0].previous.disposition, 'applicable')
  assert.throws(() => direct.correctFor(op, 1, single), /applicable/)
  assert.deepEqual(direct.explain('hyperlink').corrections, [])
  assert.deepEqual(direct.correctFor(op, 0, curly).explain(op).corrections.map(c => c.previous.index), [1, 0, 0])
})

test('a supported higher depth stays outside a basic request', () => {
  const view = snapshot({...widget, colour: {source: 'call', value: 'basic'}, observations: [
    {...support, operation: 'colour.rgb'}, {...support, operation: 'colour.basic', value: false}
  ]})
  const report = view.explain('colour')
  assert.equal(report.advice.action.text, 'plain')
  assert.equal(report.related.find(item => item.operation === 'colour.rgb').usable, false)
})

test('an explanation reports the same bounded values it captured before correction', () => {
  const once = first => {
    let read = false
    return () => { if (read) return 'private-second-read'; read = true; return first }
  }
  const forward = Object.defineProperty({kind: 'screen', limit: 12}, 'enabled', {get: once(true)})
  const path = Object.defineProperty({hops: [{kind: 'layer', handles: {}, forward}]}, 'end', {get: once('display')})
  const colour = Object.defineProperty({value: 'auto'}, 'source', {get: once('call')})
  const blocked = Object.defineProperty({}, 'blockedAt', {get: once(1)})
  const colors = Object.defineProperty({}, 'status', {get: once('absent')})
  const terminfo = Object.defineProperty({term: 'xterm', origin: 'private-source', values: {colors}},
    'status', {get: once('found')})
  const target = {...widget, observations: [support], terminfo}
  const corrected = snapshot({...target, path, colour}).correctFor(link, 0, {...support, value: false})
  const reports = [corrected.explain('colour'), corrected.explain(link), snapshot({...widget, path: blocked}).explain(link)]
  assert.equal(reports[0].terminfo.colors.original.status, 'absent')
  assert.doesNotMatch(JSON.stringify(reports), /private-/)
  assert.throws(() => snapshot({...widget, observations: [, support]}), TypeError)
})

test('corrections can become relevant after a later edit, then remain in history', () => {
  const curly = {...support, operation: 'underline.curly'}
  const single = {...support, operation: 'underline.single'}
  const view = snapshot({...widget, observations: [curly, single]})
  const first = view.correct(1, {...single, value: false})
  assert.deepEqual(first.explain(curly.operation).corrections, [])
  const second = first.correctFor(curly.operation, 0, {...curly, value: false})
  const latest = second.correctFor(curly.operation, 0, curly)
  assert.deepEqual(latest.explain(curly.operation).corrections.map(c => c.previous.index), [1, 0, 0])
})
