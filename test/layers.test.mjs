import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, catalogue, detectDelivery, measureEnvelope, measureFrame, parseReply, planAudience, tracePath} from 'terminal-capabilities'
import {record} from './records.mjs'

const trial = record('evidence/E158c.json')
const writer = {output: {kind: 'tty'}}
const display = {build: {product: 'xterm.js', version: trial.engine}}
const screen = {kind: 'screen', binary: trial.binaries.screen, version: '4.00.03', term: 'xterm-256color',
  passthrough: true, limit: 4096}
const client = {binary: trial.binaries.tmux, version: trial.tmux, term: 'xterm-256color', features: 'hyperlinks',
  request: 'hyperlinks', allowPassthrough: 'on', visible: true}
const mux = {kind: 'tmux', client, limit: 4096}
const inner = {...mux, client: {...client, term: 'screen.xterm-256color'}}
const cpr = Buffer.from('\x1b[7;13H\x1b[6n')
const bel = Buffer.from('\x1b]8;;https://example.org/study\x07there\x1b]8;;\x07')
const unknown = {kind: 'unknown'}
const infer = (layers, operation = 'hyperlink', extra) => detectDelivery({writer, display, layers, ...extra}, operation)

test('a single observation set feeds the native trace, corrections, shared client planner and sized fallback', () => {
  const original = structuredClone([inner, screen])
  const link = infer(original)
  original[0].client.allowPassthrough = 'off'
  original[1].limit = 0
  assert.equal(link.trace.outcome, 'blocked')
  assert.equal(link.trace.steps[1].kind, 'consumed')
  assert.equal(link.view.check('hyperlink').action.kind, 'fallback')
  assert.deepEqual(tracePath(capture({...writer, path: link.path}), 'hyperlink'), link.trace)
  assert.equal(link.plan(bel).action, 'wrapped')
  const paired = planAudience({operation: 'hyperlink', payload: bel, reply: 'none'}, [link.client('paired'), infer([mux]).client('paired')], true)
  assert.equal(paired.action, 'text')
  assert.equal(infer([screen, mux]).plan(bel).audience[0].opaque.reason, 'nested-terminator')
  assert.equal(infer([screen, mux]).plan(bel).action, 'text')
  for (const end of ['\x1b\\', '\x9c']) {
    const request = Buffer.from(bel.toString().replaceAll('\x07', end), 'latin1')
    assert.equal(link.plan(request).audience[0].opaque.reason, 'nested-terminator')
  }
  for (const change of [{passthrough: false}, {passthrough: undefined}, {limit: undefined}, {binary: 'other'}, {version: undefined}]) {
    assert.notEqual(infer([inner, {...screen, ...change}]).plan(bel).action, 'wrapped')
  }
  assert.equal(infer([screen], 'italic').trace.steps[0].effect, 'italic-to-inverse')
  assert.equal(infer([{...screen, term: undefined}], 'italic').trace.outcome, 'unknown')
})

test('a wrapped query to the display has a separate byte budget, gate, origin and channel', () => {
  const ask = layers => infer(layers, 'cursor.query')
  const direct = ask([mux])
  assert.equal(direct.trace.outcome, 'answered')
  assert.equal(direct.responder, 0)
  assert.equal(direct.plan(cpr).action, 'decline')
  assert.equal(direct.plan(cpr, 'paired').action, 'wrapped')
  const first = trial.cases.find(r => r.sample.name === 'forward' && r.path.join() === 'tmux,screen')
  const limit = first.sample.sent.sent.length / 2
  const plan = (budget, changes) => ask([{...inner, client: {...inner.client, ...changes}, limit: budget}, screen]).plan(cpr, 'paired')
  assert.equal(plan(limit).action, 'wrapped')
  assert.equal(plan(limit - 1).audience[0].opaque.reason, 'size-limit')
  for (const change of [{visible: false}, {visible: undefined}, {allowPassthrough: 'off'}, {version: '3.9'}, {binary: 'changed'}]) {
    assert.equal(plan(limit, change).action, 'decline')
  }
  const opaque = measureEnvelope(measureFrame(cpr), [
    {kind: 'tmux', setting: 'on', visible: true, limit}, {kind: 'screen', enabled: true, limit: 512}])
  assert.deepEqual(opaque.steps.map(s => s.size), [limit, cpr.length + 4])
  assert.throws(() => measureEnvelope({bytes: 3, escapes: 4, containsST: false}, []), /counts/)
  assert.equal(ask([screen, mux]).responder, 'unknown')
  assert.equal(ask([mux, unknown]).responder, 'unknown')
  const answer = {...screen, replies: [parseReply(Buffer.from('\x1b[3;7R'))]}
  assert.equal(ask([answer, unknown]).responder, 0)
  assert.equal(ask([unknown, answer]).responder, 'unknown')
  assert.equal(ask([unknown, answer]).trace.steps[1].source, 'reply')
  assert.equal(ask([unknown, answer]).plan(cpr, 'paired').action, 'decline')
})

test('a stale process hint cannot identify a different display or override the current reported version', () => {
  const env = {TERM_PROGRAM: 'alacritty', TERM_PROGRAM_VERSION: '0.10.1'}
  const check = (layers, display) => detectDelivery({writer: {...writer, env}, display, layers}, 'hyperlink')
  const reported = {replies: [{kind: 'version', identity: 'VTE(7600)'}]}
  const changed = check([], reported)
  assert.equal(check([]).endpoint, 'unsupported')
  assert.equal(changed.evidence.display.source, 'probe')
  assert.equal(changed.view.explain('hyperlink').parser.version, '0.76.0')
  assert.equal(changed.plan(bel).action, 'native')
  assert.equal(check([], {replies: [{kind: 'version', identity: 'VTE(7601)'}]}).endpoint, 'unknown')
  assert.equal(check([], {build: {product: 'alacritty'}}).endpoint, 'unknown')
  assert.equal(check([mux]).endpoint, 'unknown')
  const report = {...mux, client: {...client, version: undefined}, replies: [{kind: 'version', identity: 'tmux 3.8a'}]}
  assert.equal(check([report], display).plan(bel).action, 'native')
  assert.equal(check([{...report, version: '3.4'}], display).plan(bel).action, 'text')
  assert.equal(check([report]).endpoint, 'unknown')
  const via = infer([report], 'hyperlink', {end: 'unknown'})
  assert.equal(via.plan(bel).action, 'decline')
  assert.doesNotMatch(JSON.stringify(via), /39a70e|tmux 3\.8a/)
  assert.doesNotMatch(JSON.stringify(via.view.explain('hyperlink')), /39a70e|tmux 3\.8a/)
  assert.equal(detectDelivery({writer, layers: [], display: reported}, 'hyperlink', catalogue(undefined, ['F86'])).endpoint, 'unknown')
})

test('support conflicts, sink and operation policy survive measured delivery', () => {
  const scope = {target: 'console', generation: 4, recipient: 'seat'}
  const claim = (kind, value, operation = 'hyperlink') => ({scope, kind, value, operation, when: 'before', source: 'host'})
  const link = observations => infer([screen], 'hyperlink', {writer: {...writer, scope, observations}})
  assert.equal(link([claim('support', true), claim('support', false)]).endpoint, 'conflict')
  assert.equal(link([claim('permission', 'deny')]).plan(bel).action, 'text')
  const query = infer([mux], 'cursor.query', {writer: {...writer, scope, observations: [claim('permission', 'deny', 'cursor.query')]}})
  assert.equal(query.plan(cpr, 'paired').reason, 'permission.denied')
  assert.equal(infer([mux], 'hyperlink', {writer: {...writer, role: 'machine'}}).plan(bel).action, 'decline')
  assert.equal(infer([screen], 'hyperlink', {writer: {...writer, formatter: {hyperlink: 'strip'}}}).plan(bel).action, 'text')
  assert.equal(infer([screen], 'hyperlink', {writer: {...writer, activation: 'unsafe'}}).plan(bel).action, 'text')
})
