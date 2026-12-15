import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, planAppearance, planProgress, planAttention} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'widget', recipient: 'tab', generation: 2}
const support = operation => ({scope, operation, when: 'before', kind: 'support', source: 'measurement', value: true})
const permit = operation => ({...support(operation), kind: 'permission', value: 'allow', source: 'host'})
const view = (ops, extra = {}) => capture({output: {kind: 'browser'}, scope,
  observations: ops.map(o => typeof o === 'string' ? support(o) : o), ...extra})

test('E33 and E67 · clear needs a progress recipient, even when a progress add-on is installed', () => {
  const {results} = record('foundations/progress/E33.json')
  assert.deepEqual(results.map(r => r.steps.at(-1).alerts.length), [0, 4, 0, 0])
  const {paths} = record('evidence/E67.json')
  const ops = ['progress.update', 'progress.clear']
  const bar = paths.bar.rows
  assert.deepEqual(bar.map(x => x.value), [null, 30, 30, 30, 30, 'indeterminate', 100, null, 12, null, null])
  assert.deepEqual(bar.slice(3, 5).map(x => x.caption), ['paused', 'error'])
  assert.equal(bar.at(-1).alerts.length, 0)
  assert.equal(planProgress(view(ops), 'progress-only').action.kind, 'progress')
  for (const name of ['alert', 'both']) {
    assert.equal(paths[name].rows.at(-1).alerts.length, 10)
    assert.equal(planProgress(view(ops), 'collision').action.kind, 'in-band')
  }
  assert.equal(planProgress(view(ops)).action.cause, 'progress.handler-unknown')
  assert.equal(planProgress(view(ops.slice(0, 1)), 'progress-only').action.kind, 'in-band')
  assert.equal(planProgress(view(ops, {formatter: {'progress.clear': 'escape'}}), 'progress-only').action.kind, 'in-band')
  assert.equal(planProgress(view(ops, {role: 'machine'}), 'progress-only').action.kind, 'skip')
})

test('E68 · presentation does not establish an action report or a dismissal', () => {
  const {trials} = record('evidence/E68.json')
  const basic = ['notice.99', permit('notice.99')]
  const request = {protocol: 99, recipients: 1, activate: true, dismiss: true}
  for (const trial of trials) {
    const [, bell, simple, other, , updated, click, close] = trial.log.map(row => row.states[0])
    assert.equal(bell.bells, '1')
    assert.deepEqual(simple.notices, ['ONE'])
    assert.deepEqual(other.notices, ['ONE', 'TWO'])
    assert.deepEqual(updated.notices, ['ONE', 'TWO', 'FOUR'])
    const recipients = trial.log[0].states.length
    const returnPath = click.delivered.length === 1 ? 'paired' : 'unavailable'
    const ops = [...basic, 'notice.action']
    if (close.notices.length === 2) ops.push('notice.close')
    const result = planAttention(view(ops), {...request, recipients, returnPath})
    assert.equal(result.action.kind, trial.route === 'complete' ? 'use' : 'skip')
    if (result.action.kind === 'use') assert.equal(result.action.needsIdentifier, true)
    if (trial.route === 'no-close') assert.equal(planAttention(view(ops),
      {...request, returnPath, dismiss: false}).action.kind, 'use')
  }
  for (const protocol of ['bell', 9, 777, 99]) {
    const op = 'notice.' + protocol
    const input = view([op, permit(op)])
    const plain = {protocol, recipients: 1}
    assert.equal(planAttention(view([op]), plain).action.cause, 'notice.permission-required')
    assert.equal(planAttention(input, plain).action.protocol, protocol)
    assert.equal(planAttention(input, {...request, protocol}).action.kind, 'skip')
    assert.equal(planAttention(input, {...plain, recipients: 'unknown'}).action.kind, 'skip')
  }
})

test('E69 · a title pop can leave every other surface in preview', () => {
  const {cases} = record('evidence/E69.json')
  const input = view(['title.set', 'title.push', 'title.pop', 'tab.colour', 'badge', 'session.status'])
  const [before, , change, shell, pop] = cases[0].rows
  assert.equal(shell.tab, 'shell')
  assert.equal(pop.tab, before.tab)
  assert.equal(planAppearance(input, 'title.set').action.kind, 'stack')
  for (const [operation, key] of [['tab.colour', 'colour'], ['badge', 'badge'], ['session.status', 'status']]) {
    assert.equal(pop[key], change[key])
    assert.notEqual(pop[key], before[key])
    assert.equal(planAppearance(input, operation).action.kind, 'skip')
    assert.equal(planAppearance(input, operation, {scope, operation}).action.kind, 'restore')
  }
  assert.equal(cases[1].rows[4].window, 'shell')
  assert.equal(planAppearance(view(['title.set', 'title.push', 'title.reset']), 'title.set').action.kind, 'skip')
  const pane = record('evidence/E69b.json').rows
  assert.deepEqual(pane.map(r => r.surface.split('|')[1]), Array(4).fill('window'))
  const old = {scope: {...scope, recipient: 'pane'}, operation: 'title.set'}
  assert.equal(planAppearance(view(['title.set']), 'title.set', old).action.cause, 'appearance.original-mismatch')
})

test('E70 · reset, exact restoration and a nested pointer stack are separate', () => {
  for (const {adapter, rows} of record('evidence/E70.json').cases) {
    const ops = ['cursor.colour', 'cursor.reset', 'cursor.shape']
    if (adapter) ops.push('pointer.set', 'pointer.push', 'pointer.pop')
    const input = view(ops)
    assert.equal(planAppearance(input, 'pointer.set').action.kind, adapter ? 'stack' : 'skip')
    assert.equal(rows.find(r => r.stage === 'nested').style, adapter ? 'pointer' : 'text')
    assert.notEqual(rows[0].pixels, rows.find(r => r.stage === 'reset').pixels)
    assert.equal(rows[0].pixels, rows.at(-1).pixels)
    assert.equal(planAppearance(input, 'cursor.colour').action.kind, 'skip')
    const saved = {operation: 'cursor.colour', scope}
    assert.equal(planAppearance(input, 'cursor.colour', saved).action.kind, 'restore')
    assert.equal(planAppearance(input, 'cursor.shape', saved).action.kind, 'skip')
    assert.equal(planAppearance(input, 'cursor.colour', {...saved, scope: {...scope, generation: 1}}).action.kind, 'skip')
  }
})
