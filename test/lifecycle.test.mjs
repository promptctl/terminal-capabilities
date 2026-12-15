import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, planLifecycle} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'widget', recipient: 'editor', generation: 1}
const request = {protocol: 133, owner: 'shell', emitter: 'sole'}
const claim = (operation, value = true) => ({scope, operation, source: 'measurement', when: 'before', kind: 'support', value})
const grant = {...claim('shell.cwd'), source: 'host', kind: 'permission', value: 'allow'}
const input = (observations, extra = {}) => capture({output: {kind: 'browser'}, scope, observations, ...extra})
const witness = record('evidence/E71.json')
const trial = (protocol, variant) => witness.trials.find(t => t.protocol === protocol && t.variant === variant)

test('E71 • each integration preserves the observed failed and successful status and leaves omission unknown', () => {
  for (const protocol of [133, 633]) {
    const host = trial(protocol, 'direct').host
    const operation = 'shell.' + protocol
    const target = input([claim(operation)])
    const ends = host.events.filter(([, value]) => value.startsWith('D'))
    assert.deepEqual(host.events.slice(0, 3), [[protocol, 'A', 0, 0], [protocol, 'B', 7, 0], [protocol, 'C', 0, 1]])
    for (const [i, {name, status}] of witness.commands.entries()) {
      const exit = ends[i][1].split(';')[1]
      const {marks} = planLifecycle(target, {...request, protocol, ...(exit === undefined ? {} : {exitStatus: status})})
      const jump = host.jumps[2-i]
      assert.equal(marks.operation, operation)
      assert.equal(marks.action.kind, 'use')
      assert.equal(marks.action.protocol, protocol)
      assert.equal(jump.text, 'STUDY> ' + name)
      assert.equal(jump.start.y, 2*i)
      assert.equal(String(marks.action.exitStatus ?? 'unknown'), jump.status)
      assert.equal(Object.hasOwn(marks.action, 'exitStatus'), name !== 'unknown')
    }
    const other = protocol === 133 ? 633 : 133
    assert.deepEqual(planLifecycle(target, {...request, protocol: other}).marks.action,
      {kind: 'skip', cause: 'support.missing'})
  }
})

test('E34b/c • identical marker payloads and status 7 can yield different prompt navigation', () => {
  const pane = record('foundations/shell/E34b.json').runs
  const hook = pane['explicit-pane'].child
  const embedded = record('foundations/shell/E34c.json').runs['explicit-embedded-pane'].child
  assert.deepEqual(hook.stages.at(-1).shell, embedded.stages.at(-1).shell)
  for (const [owner, expected] of [[hook, 'skip'], [embedded, 'use']]) {
    const last = owner.stages.at(-1)
    assert.equal(last.pane_status, '7')
    assert.deepEqual(last.host, [])
    assert.deepEqual(last.selected.markers, [])
    // [LAW:verifiable-goals] Assess the same placement from a previous verified jump, not from D;7.
    const found = owner.navigation[0].line === 'STUDY> bad'
    const plan = planLifecycle(input([claim('shell.133', found)]), request)
    assert.equal(plan.marks.action.kind, expected)
  }
  assert.equal(pane['both-pane'].child.stages.at(-1).shell.length, 2*hook.stages.at(-1).shell.length)
  const doubled = trial(133, 'duplicate').host.jumps
  assert.deepEqual(doubled[0].start, doubled[1].start)
  const result = planLifecycle(input([claim('shell.133')]), {...request, emitter: 'duplicate'})
  assert.equal(result.marks.action.cause, 'shell.duplicate-emitter')
})

test('E71 • a pane consumes boundaries while a separately permitted directory reaches the outer widget', () => {
  const {pane, host} = trial(633, 'nested')
  assert.equal(pane.jumps[1].text, 'STUDY> bad')
  assert.ok(host.jumps.every(j => !j.text && !j.status))
  assert.equal(host.diagnostics.directory, 'provided')
  const path = {hops: [{kind: 'layer', handles: {'shell.633': 'consumed', 'shell.cwd': 'native'}}], end: 'display'}
  const plan = planLifecycle(input([claim('shell.633'), claim('shell.cwd'), grant], {path}),
    {...request, protocol: 633, owner: 'integration'})
  assert.equal(plan.marks.support, 'supported')
  assert.equal(plan.marks.delivery.at, 0)
  assert.deepEqual(plan.marks.action, {kind: 'skip', cause: 'path.consumed'})
  assert.deepEqual(plan.cwd.action, {kind: 'use', protocol: 7})
  assert.deepEqual(plan.cwd.reasons.at(-1), {rule: 'permission.allowed', evidence: [2]})
})

test('ownership, scope and working-directory permission each constrain advice without retaining a path', () => {
  const facts = [claim('shell.133'), claim('shell.cwd')]
  for (const owner of ['ordinary', 'unknown']) {
    const result = planLifecycle(input([...facts, grant]), {...request, owner})
    assert.equal(result.marks.action.cause, 'shell.not-owner')
    assert.equal(result.cwd.action.cause, 'shell.not-owner')
  }
  const stale = {...grant, scope: {...scope, generation: 0}}
  const withheld = planLifecycle(input([...facts, stale]), request)
  assert.equal(withheld.marks.action.kind, 'use')
  assert.equal(withheld.cwd.action.cause, 'shell.cwd-grant-required')
  assert.equal(trial(133, 'withheld').host.diagnostics.directory, 'absent')
  const denied = planLifecycle(input([...facts, grant, {...grant, value: 'deny'}]), request)
  assert.deepEqual(denied.cwd.reasons[0], {rule: 'permission.denied', evidence: [3]})
  const privateScope = {...scope, recipient: '/CWD_PRIVATE_E71'}
  const scoped = input([...facts, grant].map(item => ({...item, scope: privateScope})), {scope: privateScope})
  assert.doesNotMatch(JSON.stringify(planLifecycle(scoped, request)), /CWD_PRIVATE_E71/)
  const replaced = input(facts, {scope: {...scope, recipient: 'new'}})
  assert.equal(planLifecycle(replaced, request).marks.support, 'unknown')
})

test('uncertain emission, conflicting evidence and unresolved routes preserve a concrete skip reason', () => {
  const mark = claim('shell.133')
  assert.equal(planLifecycle(input([mark]), {...request, emitter: 'unknown'}).marks.action.cause, 'shell.emitter-unknown')
  assert.equal(planLifecycle(input([mark, claim('shell.133', false)]), request).marks.action.cause, 'support.conflict')
  assert.equal(planLifecycle(input([mark], {path: 'unknown'}), request).marks.action.cause, 'path.unknown')
  assert.equal(planLifecycle(input([mark], {overlap: 'machine'}), request).marks.action.cause, 'sink.shared-machine')
  assert.throws(() => planLifecycle(input([mark]), {...request, exitStatus: -1}), TypeError)
})
