import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, planAudience} from 'terminal-capabilities'
import {record} from './records.mjs'

const e14 = record('evidence/E14.json').events
const query = {operation: 'cursor.query', payload: Buffer.from('\x1b[7;13H\x1b[6n'), reply: 'required'}
const link = {operation: 'hyperlink', payload: Buffer.from('\x1b]8;;https://example.org\x07'), reply: 'none'}
const tmux = {kind: 'tmux', setting: 'on', visible: true, limit: 4096}
const screen = {kind: 'screen', enabled: true, limit: 4096}
const layer = forward => ({kind: 'layer', handles: {text: 'native'}, forward})
function client(hops, generation = 1, channel = 'paired') {
  const scope = {target: 'pane', generation, recipient: 'private-' + generation}
  return {input: capture({output: {kind: 'tty'}, scope, path: {end: 'display', hops}}),
    channel, endpoint: 'supported'}
}
const plan = (q, ...layers) => planAudience(q, [client(layers.map(layer))], true)
function wrap(bytes, kind) {
  const data = bytes.toString('latin1')
  const inside = kind === 'tmux' ? 'tmux;' + data.replaceAll('\x1b', '\x1b\x1b') : data
  return Buffer.from('\x1bP' + inside + '\x1b\\', 'latin1')
}

test('E14 • the wire prefix, nested envelopes and declared byte budget', () => {
  const sent = e14.find(e => e.label === 'FORWARD').sent
  const wire = wrap(query.payload, 'tmux')
  assert.ok(sent.startsWith(wire.toString('hex')))
  const repeated = wrap(wire, 'tmux')
  assert.equal(plan(query, {...tmux, limit: repeated.length}, tmux).action, 'wrapped')
  const tooLong = plan(query, {...tmux, limit: repeated.length - 1}, tmux)
  assert.equal(tooLong.action, 'decline')
  assert.equal(tooLong.audience[0].opaque.reason, 'size-limit')
  assert.deepEqual(tooLong.audience[0].opaque.steps.map(s => s.size), [repeated.length, wire.length])
  const nested = plan(query, tmux, screen)
  assert.equal(nested.action, 'wrapped')
  assert.equal(nested.audience[0].opaque.steps[0].size, wrap(wrap(query.payload, 'screen'), 'tmux').length)
  assert.equal(plan(query, screen, tmux).audience[0].opaque.reason, 'nested-terminator')
  const st = {...link, payload: Buffer.from('\x1b]8;;\x1b\\')}
  assert.equal(plan(st, screen).action, 'text')
  assert.equal(plan(link, screen).action, 'wrapped')
})

test('visibility, override and pane policy constrain different candidates', () => {
  for (const [setting, visible, result] of [['off', true, 'gate.off'], ['on', true, 'open'],
    ['on', false, 'hidden'], ['on', 'unknown', 'visibility.unknown'], ['all', false, 'open']]) {
    const gate = {...tmux, setting, visible}
    assert.equal(plan(query, gate).audience[0].opaque.reason, result)
    const native = {...layer(gate), overrides: {hyperlink: 'native'}}
    const report = planAudience(link, [client([native])], true)
    assert.equal(report.action, 'native')
    assert.equal(report.audience[0].native.steps[0].source, 'override')
    const disabled = {...native, handles: {hyperlink: 'native', text: 'native'}, overrides: {hyperlink: 'blocked'}}
    assert.equal(planAudience(link, [client([disabled])], true).action, result === 'open' ? 'wrapped' : 'text')
  }
  const different = [client([layer(tmux)]), client([layer(screen)], 2)]
  assert.equal(planAudience(link, different, true).reason, 'no-common-encoding')
  assert.equal(planAudience(query, different, true).reason, 'return.ambiguous')
  assert.equal(planAudience(query, [client([layer(tmux)], 1, 'unpaired')], true).reason, 'return.unpaired')
  assert.equal(planAudience(link, different, false).reason, 'audience.unknown')
  assert.equal(planAudience(query, [], true).action, 'decline')
})

test('E14 • the same pane at 80 × 24 changes its audience', () => {
  const membership = e14.filter(e => e.kind === 'membership')
  function clients(row, generation) {
    assert.deepEqual(row.pane_grid, [80, 24])
    return Object.values(row.clients).map(({features}) => client([{
      kind: 'layer', handles: {text: 'native', hyperlink: features.includes('hyperlinks') ? 'native' : 'blocked'}
    }], generation))
  }
  const together = planAudience(link, clients(membership[1], 1), true)
  const replaced = planAudience(link, clients(membership.at(-1), 2), true)
  assert.deepEqual(together.audience.map(a => a.direct), [false, true])
  assert.equal(together.action, 'text')
  assert.equal(replaced.action, 'native')
  assert.deepEqual(replaced.audience.map(a => a.generation), [2, 2])
  assert.ok(!JSON.stringify(together).includes('private-'))
})

test('F40 • CPR settles only the pane operation, even without the client acknowledgement', () => {
  const arm = record('foundations/images/E35b.json').runs.tmux.child.arms[0]
  const raw = Buffer.from(arm.replies, 'hex').toString()
  const cpr = '\x1b[8;1R'
  assert.equal(raw, cpr + '\x1b_Gi=73;OK\x1b\\')
  const pane = {...layer(tmux), handles: {'cursor.query': 'answered'}}
  const image = {operation: 'image', payload: Buffer.from('\x1b_G' + arm.header + ';\x1b\\'), reply: 'required'}
  const routes = [client([pane])]
  const outer = planAudience(image, routes, true)
  assert.equal(outer.action, 'wrapped')
  const local = planAudience(query, routes, true).audience[0].native
  assert.equal(local.outcome, 'answered')
  for (const transcript of [raw, cpr]) {
    // The caller still owns each request. B3 exercises recognition across arbitrary chunk boundaries.
    const pending = new Map([[cpr, local], [raw.slice(cpr.length), outer]])
    pending.delete(transcript.slice(0, cpr.length))
    assert.deepEqual([...pending.values()], [outer])
    pending.delete(transcript.slice(cpr.length))
    assert.equal(pending.size, transcript === raw ? 0 : 1)
  }
})

test('partial wrappers preserve application order even when sizing stops early', () => {
  const both = plan(query, {...tmux, setting: 'off'}, {...screen, enabled: false})
  assert.equal(both.audience[0].opaque.at, 0)
  const incomplete = client([{kind: 'unknown'}, layer(tmux), layer(screen)])
  const {opaque} = planAudience(query, [incomplete], true).audience[0]
  assert.equal(opaque.reason, 'wrapper.unknown')
  assert.equal(opaque.at, 0)
  assert.deepEqual(opaque.steps.map(s => s.at), [1, 2])
})
