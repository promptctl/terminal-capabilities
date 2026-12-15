import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, planMouse} from 'terminal-capabilities'

const scope = {target: 'stdout', generation: 1, recipient: 'editor'}
const target = {scope, output: {kind: 'browser'}, path: 'direct'}
const support = operation => ({scope, source: 'measurement', operation, when: 'before', kind: 'support', value: true})
const mode = status => ({kind: 'mode', mode: 1002, status})
const request = {mode: 1002, encoding: 'sgr', coordinates: 'cell'}
const needed = ['mouse.press', 'mouse.release', 'mouse.wheel', 'mouse.modifier', 'mouse.reserved',
  'mouse.drag', 'mouse.encoding.sgr', 'mouse.coordinates.cell', 'mouse.mode.1002.enable',
  'mouse.mode.1002.restore', 'mouse.mode.1006.enable', 'mouse.mode.1006.restore', 'input.raw']
const resetModes = [1000, 1002, 1003, 1006, 1016]
const declareResetModes = session => resetModes.forEach(number => session.declare({kind: 'mode', mode: number, status: 'reset'}))

test('A mouse pair needs a current reset report and delivered evidence for each requested behavior', () => {
  const session = createSession({...target, observations: needed.map(support)})
  declareResetModes(session)
  const plan = planMouse(session.snapshot(), request)
  assert.deepEqual(plan.scope, scope)
  assert.equal(plan.generation, 1)
  assert.equal(plan.status, 'reset')
  assert.equal(plan.action.kind, 'pair')
  assert.deepEqual(plan.action.operations, ['mouse.mode.1002.enable', 'mouse.mode.1006.enable'])
  assert.deepEqual(plan.action.finally, ['mouse.mode.1006.restore', 'mouse.mode.1002.restore'])
  assert.equal(plan.keyboardFallback.kind, 'available')
})

test('Unknown, inherited and stale tracking remains read-only', () => {
  const session = createSession({...target, observations: needed.map(support)})
  assert.equal(planMouse(session.snapshot(), request).action.kind, 'preserve')
  session.declare(mode('set'))
  assert.equal(planMouse(session.snapshot(), request).action.cause, 'mode.set')
  session.attach({...target, scope: {...scope, generation: 2}})
  assert.equal(planMouse(session.snapshot(), request).status, 'unknown')
  assert.equal(planMouse(session.snapshot(), request).action.cause, 'mode.unknown')
})

test('Missing or conflicting delivery evidence blocks only the mouse action and reports keyboard fallback separately', () => {
  const observations = needed.map(support)
  observations.push({...support('mouse.drag'), value: false})
  const session = createSession({...target, observations})
  declareResetModes(session)
  const plan = planMouse(session.snapshot(), request)
  assert.equal(plan.action.kind, 'preserve')
  assert.equal(plan.action.cause, 'operation.mouse.drag')
  assert.equal(plan.operations['mouse.drag'].support, 'conflict')
  assert.equal(plan.keyboardFallback.kind, 'available')
})

test('Encoding, coordinate units, mode state and key fallback have independent evidence', () => {
  const observations = needed.filter(operation => operation !== 'input.raw')
    .map(support).concat([{...support('input.raw'), value: false}])
  const session = createSession({...target, observations})
  declareResetModes(session)
  const plan = planMouse(session.snapshot(), request)
  assert.equal(plan.operations['mouse.encoding.sgr'].support, 'supported')
  assert.equal(plan.operations['mouse.coordinates.cell'].support, 'supported')
  assert.equal(plan.keyboardFallback.kind, 'blocked')
  assert.equal(plan.action.kind, 'pair')
})

test('Pixel coordinates acquire and restore 1016 independently from tracking and SGR 1006', () => {
  const observations = needed.filter(operation => !['mouse.coordinates.cell', 'mouse.mode.1006.enable',
    'mouse.mode.1006.restore'].includes(operation)).concat(['mouse.coordinates.pixel',
    'mouse.mode.1006.enable', 'mouse.mode.1006.restore', 'mouse.mode.1016.enable', 'mouse.mode.1016.restore'])
    .map(support)
  const session = createSession({...target, observations})
  declareResetModes(session)
  const plan = planMouse(session.snapshot(), {...request, coordinates: 'pixel'})
  assert.deepEqual(plan.action.operations,
    ['mouse.mode.1002.enable', 'mouse.mode.1016.enable'])
  assert.deepEqual(plan.action.finally,
    ['mouse.mode.1016.restore', 'mouse.mode.1002.restore'])
})

import {record} from './records.mjs'
test('E62d · the widget switched encoding while the pane retained cells. Guard inherited tracking', () => {
  const cases = record('evidence/E62d.json').cases.filter(t => t.id === 'pixel-1016')
  const flags = cases.map(t => t.app.queries_after_set.slice(-2).map(q => q.status))
  assert.deepEqual(flags, [[2, 1], [1, 0]])
  const session = createSession({...target, observations: needed.filter(op => op !== 'mouse.reserved').map(support)})
  declareResetModes(session)
  assert.equal(planMouse(session.snapshot(), request).action.kind, 'pair')
  session.declare({kind:'mode', mode:1003, status:'set'})
  assert.equal(planMouse(session.snapshot(), request).action.kind, 'preserve')
  assert.throws(() => planMouse(session.snapshot(), {...request, encoding:'legacy', coordinates:'pixel'}))
})
