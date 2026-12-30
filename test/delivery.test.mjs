import assert from 'node:assert/strict'
import test from 'node:test'
import {catalogue, chooseDelivery, queryBytes} from 'terminal-capabilities'
import {record} from './records.mjs'

const control = record('evidence/E86b.json')
const display = {build: {product: 'xterm.js', version: '6.0.0'}}
const writer = {output: {kind: 'tty'}}
const frame = {operation: 'hyperlink', payload: Buffer.from('\x1b]8;;https://example.org\x07label\x1b]8;;\x07'), reply: 'none'}
const recipients = control.rows.map((row, i) => ({privateWriter: i, channel: 'paired', destination: {writer, display, layers: [{
  kind: 'tmux', limit: 100, client: {version: control.version, binary: control.binary, term: 'xterm-256color',
    request: row.request || 'default', features: row.before.client.split('|').at(-1), allowPassthrough: row.before.option, visible: true}
}]}}))
const [off, wrap, native, both] = recipients
const plan = (members, opts = {}) => chooseDelivery(opts.request ?? frame, {members, complete: opts.complete ?? true}, opts.rules)

test('shared and separately addressed clients use the same route and budget decisions', () => {
  assert.deepEqual(plan([wrap,both]).action, {kind: 'common', encoding: 'wrapped', wrappers: ['tmux']})
  assert.deepEqual(plan([wrap,native]).action, {kind: 'private', writes: [
    {index: 1, encoding: 'wrapped', wrappers: ['tmux']}, {index: 2, encoding: 'native'}
  ]})
  const mixed = plan([native,off])
  assert.deepEqual(mixed.action.writes, [{index: 2, encoding: 'native'}, {index: 0, encoding: 'text'}])
  assert.ok(!JSON.stringify(mixed).includes('writes'))
  assert.deepEqual(plan([wrap, {...native, privateWriter: undefined}]).action, {kind: 'common', encoding: 'text'})
  assert.deepEqual(plan([wrap, {...native, privateWriter: wrap.privateWriter}]).action, {kind: 'common', encoding: 'text'})
  const rules = catalogue(undefined, ['F33'])
  assert.deepEqual(plan([wrap,native], {rules}).action.writes, [{index: 1, encoding: 'text'}, {index: 2, encoding: 'native'}])
})

test('withheld membership and paired clients on shared input decline safely', () => {
  assert.equal(plan([wrap,native], {complete: false}).reasons[0].rule, 'audience.unknown')
  const request = {operation: 'cursor.query', payload: queryBytes({kind:'cursor'}), reply: 'none'}
  assert.equal(plan([wrap,both], {request}).reasons[0].rule, 'return.ambiguous')
  assert.equal(plan([wrap], {request}).action.encoding, 'wrapped')
})

test('one operation is captured before destination callbacks run', () => {
  let reads = 0
  const transmission = {payload: Buffer.from('ordinary text'), reply: 'none',
    get operation() { return reads++ === 0 ? 'text' : 'hyperlink' }}
  const destination = {writer, layers: []}
  const result = plan([{destination, channel: 'unknown', privateWriter: 0}], {request: transmission})
  assert.equal(reads, 1)
  assert.deepEqual(result.action, {kind: 'common', encoding: 'native'})
})

test('a shared writer slot gives no basis for a private write', () => {
  const blocked = {...native, privateWriter: wrap.privateWriter, destination: {...native.destination,
    writer: {...writer, formatter: {text: 'strip', hyperlink: 'strip'}}}}
  const result = plan([wrap,blocked])
  assert.equal(result.action.kind, 'decline')
  assert.equal(result.members[0].privateWriterReason, 'private.writer-conflict')
  assert.equal(result.members[0].included, false)
})
