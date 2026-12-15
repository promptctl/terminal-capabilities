import assert from 'node:assert/strict'
import test from 'node:test'
import {assess, capture} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'stderr', generation: 2, recipient: 'view'}
const widget = {scope, output: {kind: 'browser'}}
function observation(kind, value, extra = {}) {
  return {scope, operation: 'hyperlink', source: 'widget', when: 'before', kind, value, ...extra}
}

test('one capture owns only the selected facts, never the stream or environment', () => {
  const output = {isTTY: true, get write() { throw Error('stream was enumerated') }}
  const env = {TERM: 'vt100', NO_COLOR: '', get SECRET() { throw Error('environment was enumerated') }}
  const formatter = {hyperlink: 'escape', colour: 'preserve'}
  const fact = observation('support', true, {scope: {...scope}})
  const tty = capture({scope, env, output, formatter, observations: [fact]})
  const file = capture({output: {kind: 'file'}, role: 'machine', env})
  const browser = capture(widget)
  output.isTTY = false
  env.TERM = 'other'
  formatter.hyperlink = 'preserve'
  fact.scope.generation++
  fact.value = false
  assert.equal(tty.output.isTTY, true)
  assert.deepEqual(tty.env, {TERM: 'vt100', NO_COLOR: ''})
  assert.deepEqual(tty.formatter, {hyperlink: 'escape', colour: 'preserve'})
  assert.equal(file.role, 'machine')
  assert.equal(browser.output.isTTY, undefined)
  assert.equal(browser.overlap, 'unknown')
  assert.equal(assess(tty, 'hyperlink').support, 'supported')
  assert.throws(() => { tty.observations[0].scope.target = 'stdout' }, TypeError)
  assert.throws(() => { tty.env.TERM = 'changed' }, TypeError)
})

test('only comparable claims vote, with the original observation indexes', () => {
  const independent = [observation('permission', 'deny'), observation('state', 'disabled'),
    observation('preference', 'always'), observation('support', false, {operation: 'motion'}),
    ...[{generation: 1}, {target: 'stdout'}, {recipient: 'other'}].map(change =>
      observation('support', false, {scope: {...scope, ...change}}))]
  for (const [values, expected] of [[[], 'unknown'], [[true], 'supported'],
    [[false], 'unsupported'], [[false, true, true], 'conflict']]) {
    const observations = independent.concat(values.map(value => observation('support', value)))
    const result = assess(capture({...widget, observations}), 'hyperlink')
    assert.equal(result.support, expected)
    assert.deepEqual(result.before, [0, 1, 2, ...values.map((_, i) => i + 7)])
    assert.deepEqual(result.discarded, [3, 4, 5, 6])
    assert.deepEqual(result.reasons[0].evidence, values.map((_, i) => i + 7))
    assert.ok(result.reasons[0].rule)
  }
  assert.throws(() => capture({output: {}, observations: independent}), /scope/)
  assert.throws(() => capture({...widget, observations: [observation('effect', 'succeeded')]}), /phase/)
  assert.throws(() => capture({...widget, observations: [observation('support', 'false')]}), /value/)
})

test('E21 • equal pipe hints conceal whether the downstream parser gets a complete report', () => {
  const cli = record('foundations/model/E21.json').slices.E15
  const separate = cli['pipes/missing'].sinks.stdout
  const merged = cli['merged/missing'].sinks.merged
  assert.equal(separate.kind, merged.kind)
  assert.doesNotThrow(() => JSON.parse(separate.utf8))
  assert.throws(() => JSON.parse(merged.utf8), SyntaxError)
  const describe = overlap => capture({output: {kind: 'pipe', isTTY: false}, overlap})
  assert.deepEqual(describe('separate').output, describe('machine').output)
  assert.equal(describe('machine').overlap, 'machine')
  assert.equal(describe().overlap, 'unknown')
})

test('E26 • a current declining handler cannot predict the callback used on a replaced row', () => {
  const cases = record('foundations/browser/E26.json').cases.filter(r => !r.active && r.route === 'direct')
  const [reuse, move] = ['reuse', 'move'].map(history => cases.find(r => r.history === history))
  assert.equal(reuse.text, move.text)
  assert.deepEqual(reuse.widget, move.widget)
  const outcomes = [reuse, move].map(row => {
    const state = observation('state', row.active ? 'enabled' : 'disabled')
    const [{accepted}] = row.clicks[1][1]
    const effect = observation('effect', accepted ? 'succeeded' : 'failed', {when: 'after'})
    const result = assess(capture({...widget, observations: [state, effect]}), 'hyperlink')
    assert.equal(result.support, 'unknown')
    assert.deepEqual(result.before, [0])
    assert.deepEqual(result.after, [1])
    return effect.value
  })
  assert.deepEqual(outcomes, ['succeeded', 'failed'])
})

test('E32 • only the provider can attest to the grant or the effect of a silent write', () => {
  const rows = record('foundations/clipboard/E32.json').results.filter(r => r.operation === 'write')
  const subject = {scope: {...scope, recipient: 'clipboard'}, operation: 'clipboard.write', source: 'provider'}
  const target = {...widget, scope: subject.scope}
  const [yes, no] = ['both', 'read-only'].map(policy => rows.find(r => r.policy === policy))
  assert.deepEqual(yes.responses, no.responses)
  assert.deepEqual([yes.provider, no.provider], ['updated', 'unchanged'])
  for (const row of [yes, no]) {
    const grant = observation('permission', row.policy === 'both' ? 'allow' : 'deny', subject)
    const effect = observation('effect', row.provider === 'updated' ? 'succeeded' : 'failed',
      {...subject, when: 'after'})
    const input = capture({...target, observations: [grant, effect]})
    const writer = assess(capture(target), subject.operation)
    const host = assess(input, subject.operation)
    assert.equal(writer.support, 'unknown')
    assert.deepEqual(writer.before, [])
    assert.deepEqual(host.before, [0])
    assert.deepEqual(host.after, [1])
    assert.deepEqual(host.reasons, writer.reasons)
  }
})

test('invalid JavaScript hints cannot silently turn a machine sink into a human one', () => {
  for (const input of [{role: 'other'}, {overlap: 'machnie'}, {output: {kind: 'widget'}},
    {output: {isTTY: 'false'}}, {formatter: {hyperlink: 'maybe'}}]) {
    assert.throws(() => capture({...widget, ...input}), TypeError)
  }
})
