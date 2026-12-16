import test from 'node:test'
import assert from 'node:assert/strict'
import {selectWriter, snapshot, planText, planProgress, planPreview, planAudience} from 'terminal-capabilities'
import {record} from './records.mjs'

const pipe = {output: {kind: 'pipe'}}
const machine = {...pipe, role: 'machine', sink: 'private-report'}
const terminal = {output: {kind: 'tty'}, sink: 'private-display'}
const scope = {target: 'private-handle', generation: 1, recipient: 'private-person'}

test('F20 • protect every report before selecting a single human writer', () => {
  const first = {...pipe, sink: machine.sink, overlap: 'separate'}
  const result = selectWriter([first, terminal, machine])
  assert.deepEqual(result.action, {kind: 'write', index: 1})
  assert.equal(result.checks[0].action.cause, 'sink.shared-machine')
  assert.doesNotMatch(JSON.stringify(result), /private-/)
  assert.throws(() => { result.checks[0].reasons[0].rule = 'other' }, TypeError)
  assert.equal(selectWriter([pipe, machine]).checks[0].action.cause, 'sink.unknown-overlap')
  assert.equal(selectWriter([terminal, machine, {...pipe, role: 'machine'}]).action.kind, 'decline')
  assert.equal(selectWriter([machine, {...pipe, overlap: 'separate', role: 'pager'}]).action.index, 1)
  assert.equal(selectWriter([{...terminal, overlap: 'machine'}, terminal]).action.kind, 'decline')
  assert.equal(selectWriter([pipe]).action.index, 0)
  assert.deepEqual(selectWriter([]).action, {kind: 'decline'})
  assert.throws(() => selectWriter([{...pipe, sink: ''}]), /sink/)
})

// [LAW:verifiable-goals] Check the actions that cause writes, independently of reason strings.
function compare(target, eligible) {
  const view = snapshot(target)
  const input = view.input
  assert.equal(selectWriter([target]).action.kind, eligible ? 'write' : 'decline')
  assert.equal(view.explain('text').advice.action.kind, eligible ? 'write' : 'reroute')
  assert.equal(planText(input, 'problem').action.kind, eligible ? 'preserve' : 'reroute')
  assert.equal(view.check('italic').action.text, eligible ? 'plain' : 'reroute')
  assert.equal(view.check('hyperlink').action.text, eligible ? 'plain-url' : 'reroute')
  assert.equal(planProgress(input).action.kind, eligible ? 'in-band' : 'skip')
  assert.equal(planPreview(input, []).action.kind, eligible ? 'text' : 'skip')
}

test('E81 • negative and conflicting text evidence remove the same alternatives', () => {
  for (const {job, name, target} of record('evidence/E81.json').rows) {
    if (job === 'text') compare(target, name === 'unknown' || name === 'yes')
  }
  const reject = {scope, source: 'host', operation: 'text', kind: 'permission', when: 'before', value: 'deny'}
  const target = {...terminal, scope, observations: [reject], links: 'always'}
  compare(target, false)
  assert.deepEqual(selectWriter([target]).checks[0].reasons[0].evidence, [0])
  assert.equal(planAudience({operation: 'hyperlink', payload: Uint8Array.of(1), reply: 'none'},
    [{input: snapshot(target).input, channel: 'unpaired', endpoint: 'unsupported'}], true).action, 'decline')
  compare({...pipe, scope, observations: [{...reject, scope: {...scope, generation: 0}}]}, true)
  compare({...pipe, scope, observations: [{...reject, kind: 'state', value: 'disabled'}]}, false)
  compare({...pipe, scope, observations: [{...reject, kind: 'preference', value: 'never'}]}, false)
})

test('an unknown earlier hop cannot undo a known loss of text', () => {
  for (const text of ['blocked', 'consumed']) {
    const path = {hops: [{kind: 'unknown'}, {kind: 'layer', handles: {text}}], end: 'display'}
    compare({...pipe, path}, false)
    assert.equal(selectWriter([{...pipe, path}, terminal]).action.index, 1)
  }
  for (const text of ['escape', 'unknown']) compare({...pipe, formatter: {text}}, false)
  compare({...pipe, formatter: {hyperlink: 'escape'}}, true)
})
