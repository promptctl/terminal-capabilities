import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, detectGeometry, detectRegion} from 'terminal-capabilities'

const grid = detectGeometry({isTTY: true, columns: 16, rows: 6})
const requested = {top: 2, bottom: 5, direction: 'up'}
const values = {cup: 'move', csr: 'limits', ind: 'lf', dl1: 'delete', ri: 'reverse', sc: 'save', rc: 'restore', smam: 'on', rmam: 'off'}
const terminfo = {term: 'test', status: 'found', origin: 'host', values}
const state = {margins: {top: 1, bottom: 6}, origin: 'screen', autoWrap: true, pendingWrap: false, saved: 'free', buffer: 'main'}
const plan = (delta, extra, target = requested) =>
  detectRegion(capture({output: {isTTY: true}, terminfo, ...extra}), grid, {...state, ...delta}, target)

test('the boundary address follows the active origin and requested direction', () => {
  assert.equal(plan().action.row, 2)
  assert.equal(plan({origin: 'region'}).action.row, 1)
  assert.equal(plan({origin: 'region'}, {}, {...requested, direction: 'down'}).action.row, 1)
  assert.deepEqual(plan().action.reset, state.margins)
  assert.equal(plan({autoWrap: false}).wrap.usable, false)
  assert.equal(plan({autoWrap: false}).action.kind, 'confine')
  assert.equal(plan({}, {}, {top: 1, bottom: 6, direction: 'up'}).action.reason, 'region.bounds')
  assert.throws(() => plan({}, {}, {...requested, top: 0}), RangeError)
})

test('unknown, unavailable and directly rejected changes cannot be combined', () => {
  for (const key of ['saved', 'margins', 'pendingWrap', 'autoWrap', 'origin', 'buffer']) {
    assert.equal(plan({[key]: undefined}).action.status, 'unknown')
  }
  assert.equal(plan({pendingWrap: true}).action.status, 'unavailable')
  assert.equal(plan({margins: requested}).action.status, 'unavailable')
  for (const op of ['margins.reset', 'cursor.restore', 'scroll.up']) {
    assert.equal(plan({}, {formatter: {[op]: 'strip'}}).action.status, 'unavailable')
  }
  const scope = {target: 'writer', recipient: 'editor', generation: 0}
  const observations = [{scope, operation: 'scroll.up', when: 'before', source: 'measurement', kind: 'support', value: false}]
  assert.equal(plan({}, {scope, observations}).action.status, 'unsupported')
  assert.ok(plan({}, {scope, observations}).down.usable)
  assert.equal(plan({}, {path: 'unknown'}).action.status, 'unknown')
})

test('M14.7b • an index can append to history while deleting at the upper boundary preserves it', () => {
  const result = plan()
  assert.equal(result.up.selected, 'dl1')
  assert.equal(result.index.selected, 'ind')
  const strip = plan({}, {formatter: {'scroll.index': 'strip'}})
  assert.equal(strip.index.usable, false)
  assert.equal(strip.action.kind, 'confine')
  const missing = plan({}, {terminfo: {...terminfo, corrections: {dl1: {status: 'absent'}}}})
  assert.equal(missing.index.usable, true)
  assert.equal(missing.action.kind, 'decline')
  assert.equal(missing.action.status, 'unknown')
})

test('the current screen and a rejected operation cannot be hidden by other inputs', () => {
  const scope = {target: 'writer', recipient: 'editor', generation: 0}
  const fact = {scope, when: 'before', source: 'measurement'}
  const buffer = {...fact, operation: 'screen.alternate', kind: 'state', value: 'enabled'}
  assert.equal(plan({}, {scope, observations: [buffer]}).action.reason, 'screen.conflict')
  assert.equal(plan({buffer: undefined}, {scope, observations: [buffer]}).action.kind, 'confine')
  const rejected = {...fact, operation: 'scroll.up', kind: 'support', value: false}
  assert.equal(plan({}, {scope, terminfo: undefined, observations: [rejected]}).action.status, 'unsupported')
})
