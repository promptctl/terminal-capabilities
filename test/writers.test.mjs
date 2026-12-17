import test from 'node:test'
import assert from 'node:assert/strict'
import {planDiagnostic, selectWriter, snapshot, planText, planProgress, planPreview, planAudience} from 'terminal-capabilities'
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

test('a broadcast cannot send rejected text directly or through a wrapper', () => {
  const refusal = {scope, source: 'host', operation: 'text', kind: 'support', when: 'before', value: false}
  const forward = {kind: 'tmux', setting: 'all', visible: true, limit: 256}
  const layer = {kind: 'layer', handles: {}, forward}
  for (const hops of [[], [layer]]) {
    const input = snapshot({...terminal, path: {end: 'display', hops}, scope, observations: [refusal]}).input
    for (const operation of ['text', 'hyperlink', 'italic', 'glyph']) {
      const request = {operation, payload: Uint8Array.of(65), reply: 'none'}
      const client = {input, channel: 'unpaired', endpoint: 'supported'}
      const result = planAudience(request, [client], true)
      assert.equal(result.action, 'decline')
      assert.equal(result.reason, 'support.absent')
    }
  }
})

test('a duplicate scope cannot erase a refusal, and a text check never runs the colour resolver', () => {
  const refused = {...terminal, scope, observations: [
    {scope, source: 'host', operation: 'text', kind: 'state', when: 'before', value: 'disabled'}]}
  assert.throws(() => selectWriter([refused, {...terminal, scope}]), /Duplicate writer scope/)
  assert.deepEqual(selectWriter([refused]).checks[0].reasons[0].evidence, [0])
  const guarded = selectWriter([machine, {...terminal, resolveColour() { throw Error('unexpected callback') }}])
  assert.deepEqual(guarded.checks[0].reasons.map(r => r.rule), ['sink.machine', 'support.missing'])
  assert.equal(guarded.action.index, 1)
})

test('selection indexes the array and the known report alias takes priority over formatter effects', () => {
  const list = [machine, {...pipe, sink: machine.sink, formatter: {text: 'escape'}}, terminal]
  list[Symbol.iterator] = function* () { yield terminal; yield machine }
  const choice = selectWriter(list)
  assert.equal(list[choice.action.index], terminal)
  assert.equal(choice.checks[1].action.cause, 'sink.shared-machine')
  const before = {scope, when: 'before', source: 'host', kind: 'support'}
  const view = snapshot({...terminal, scope, observations: [
    {...before, operation: 'text', value: false}, {...before, operation: 'underline.single', value: true}]})
  assert.equal(view.check('underline.curly').action.text, 'reroute')
  assert.equal(view.check('colour').action.text, 'reroute')
})

test('only writer facts participate in selection', () => {
  assert.throws(() => selectWriter(pipe), /array/)
  assert.throws(() => selectWriter([{output: false}]), /descriptor/)
  assert.equal(selectWriter([{...terminal, get terminfo() { throw Error('unexpected lookup') }}]).action.index, 0)
})

test('a rejected span can still release the previous underline', () => {
  const facts = {source: 'host', scope, when: 'before', kind: 'support'}
  const view = snapshot({...terminal, scope, observations: [
    {...facts, operation: 'text', value: false}, {...facts, operation: 'underline.reset', value: true}]})
  assert.equal(view.check('underline.reset').action.kind, 'use')
  const clear = {operation: 'underline.reset', payload: Buffer.from('\x1b[24m'), reply: 'none'}
  assert.equal(planAudience(clear, [{input: view.input, channel: 'unpaired', endpoint: 'supported'}], true).action, 'native')
})

test('writer facts use the captured subject and indexed path', () => {
  let reads = 0
  const observed = {scope, source: 'host', kind: 'support', when: 'before', value: false,
    get operation() { return ++reads === 1 ? 'text' : 'glyph' }}
  const env = {get FORCE_COLOR() { throw Error('Unexpected colour convention') }}
  assert.equal(selectWriter([{...terminal, env, scope, observations: [observed]}]).action.kind, 'decline')
  const hops = [{kind: 'layer', handles: {text: 'blocked'}}]
  hops[Symbol.iterator] = function* () {}
  assert.equal(selectWriter([{...terminal, path: {end: 'display', hops}}]).action.kind, 'decline')
})

test('the selected diagnostic is evaluated on one capture after reconciling later aliases', () => {
  const reads = new Set()
  function once(key, value) {
    assert.ok(!reads.has(key), key)
    reads.add(key)
    return value
  }
  const rejected = {sink: machine.sink, output: {kind: 'tty'}, overlap: 'separate',
    env: {get FORCE_COLOR() { throw Error('unused convention') }},
    get resolveColour() { throw Error('unused resolver') },
    get terminfo() { throw Error('unused database') }}
  const env = {get TERM() { return once('term', 'xterm-256color') }}
  const chosen = {sink: 'private-spare',
    get inputs() { throw Error('unavailable input') },
    get motion() { throw Error('unused motion') },
    get output() { return once('output', {endpoint: {
    platform: 'posix', direction: 'output', handle: 'private-fd', transport: 'pty'}}) },
    get env() { return once('env', env) },
    resolveColour(env) { return once('resolver', env.TERM === 'xterm-256color' ? 'indexed' : 'never') },
    links: 'always', formatter: {hyperlink: 'escape'}}
  const inputs = [rejected, chosen, {...machine, env}]
  inputs[Symbol.iterator] = function* () {}
  const {action, checks} = planDiagnostic(inputs)
  assert.equal(checks[0].action.cause, 'sink.shared-machine')
  assert.equal(action.index, 1)
  assert.deepEqual(action.text, checks[1])
  assert.equal(action.vtOutput.rule, 'vt.terminal')
  assert.equal(action.colour.action.encoding, 'indexed')
  assert.equal(action.hyperlink.action.text, 'plain-url')
  assert.equal(action.hyperlink.action.cause, 'formatter.escape')
  assert.equal(reads.size, 4)
  assert.ok(Object.isFrozen(action))
  assert.doesNotMatch(JSON.stringify({action, checks}), /private-/)
  assert.deepEqual(planDiagnostic([rejected, machine]).action, {kind: 'decline'})
})

test('text eligibility survives independent restrictions on decoration', () => {
  const output = {endpoint: {platform: 'windows', handle: 'err', direction: 'output', mode: {status: 'read', flags: 3}}}
  const intent = {links: 'always', colour: {source: 'flag', value: 'indexed'},
    get resolveColour() { throw Error('explicit preference') }}
  const result = planDiagnostic([Object.assign(Object.create(intent), {output})]).action
  assert.equal(result.text.action.kind, 'write')
  assert.equal(result.hyperlink.action.cause, 'vt.disabled')
  assert.equal(result.colour.action.cause, 'vt.disabled')
  const target = Object.assign(Object.create(intent), terminal, {formatter: {colour: 'strip'}})
  const spare = planDiagnostic([{...terminal, path: {end: 'display', hops: [{kind: 'layer', handles: {text: 'blocked'}}]}}, target])
  assert.equal(spare.action.index, 1)
  assert.equal(spare.action.colour.action.text, 'plain')
  assert.equal(spare.action.hyperlink.action.kind, 'use')
})

test('a logger and a direct fallback on one descriptor share facts within one call only', () => {
  let n = 0
  const output = {get isTTY() { return ++n > 1 }}
  const writer = {output, env: {TERM: 'xterm-256color'}}
  const logger = {...writer, formatter: {text: 'escape'}}
  const first = planDiagnostic([logger, writer]).action
  assert.equal(first.index, 1)
  assert.equal(first.colour.action.text, 'plain')
  assert.equal(n, 1)
  assert.equal(planDiagnostic([logger, writer]).action.colour.action.encoding, 'indexed')
  assert.equal(n, 2)
  const pipe = {endpoint: {direction: 'output', platform: 'posix', handle: 'fd', transport: 'pipe'}}
  const staged = planDiagnostic([{output: pipe, formatter: logger.formatter}, {output: pipe, role: 'pager'}])
  assert.equal(staged.action.vtOutput.status, 'replay')
})
