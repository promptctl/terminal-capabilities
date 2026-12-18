import test from 'node:test'
import assert from 'node:assert/strict'
import {catalogue, createSession, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const raw = record('evidence/E100.json')
const build = {product: 'xterm.js', version: '6.0.0'}
const output = {kind: 'tty'}
const scope = {target: 'out', generation: 1, recipient: 'surface'}
const op = 'underline.curly'
const path = hop => ({hops: [hop], end: 'display'})
function tmux(host) {
  const [term, , , features] = raw.rows.find(r => r.host === host).writer.before.split('|')
  return {kind: 'tmux', client: {version: raw.tmux, term, binary: raw.binaries.tmux, features, visible: true}}
}
const line = (target, rules) => snapshot({output, ...target}, rules).check(op)

test('F95 • effective shape features and exact build points are independently withdrawable', () => {
  for (const host of ['tmux', 'styled']) {
    const hop = tmux(host)
    const target = {build, path: path(hop)}
    for (const shape of ['underline.double', op]) {
      const view = snapshot({output, ...target})
      const answer = view.check(shape)
      assert.equal(answer.action.kind, host === 'styled' ? 'use' : 'fallback')
      if (host === 'tmux') assert.equal(answer.action.text, 'underline.single')
      const id = view.explain(shape).delivery.steps[0].line.rules[0].id
      const withdrawn = snapshot({output, ...target}, catalogue(undefined, [{rule: id}]))
      assert.equal(withdrawn.check(shape).action.text, 'underline.single')
    }
    for (const features of [[], '']) {
      const empty = {kind: 'tmux', client: {...hop.client, features}}
      assert.equal(line({build, path: path(empty)}).action.text, 'underline.single')
    }
    for (const lost of [{binary: undefined}, {visible: false}, {term: 'other'}, {features: undefined}]) {
      assert.equal(line({build, path: path({kind: 'tmux', client: {...hop.client, ...lost}})}).action.text, 'plain')
    }
  }
  assert.equal(line({build}).action.kind, 'use')
  assert.equal(line({build}, catalogue(undefined, ['F95'])).support, 'unknown')
  for (const change of [{version: '6.0.1'}, {variant: 'fork'}]) {
    assert.equal(line({build: {...build, ...change}}).action.text, 'plain')
  }
})

test('F95 • Screen transforms double and curly differently, both can use the single path', () => {
  const view = snapshot({output, build, path: path({kind: 'screen', version: '4.00.03', profile: 'E04'})})
  assert.equal(view.explain('underline.double').delivery.steps[0].effect, 'single-underline')
  assert.equal(view.explain(op).delivery.steps[0].effect, 'single-underline-and-inverse')
  assert.equal(view.check(op).action.text, 'underline.single')
})

test('A matching description advertises only a recognized encoding', () => {
  const terminfo = {term: 'local', origin: 'db', status: 'found', values: {Smulx: '\x1b[4:%p1%dm'}}
  const target = {env: {TERM: 'local'}, terminfo}
  assert.equal(line(target).reasons[0].rule, 'terminfo.Smulx')
  assert.equal(line({terminfo, env: {TERM: 'different'}}).support, 'unknown')
  for (const Smulx of ['arbitrary', '', true, {status: 'absent'}, {status: 'cancelled'}]) {
    const item = {...terminfo, corrections: {Smulx, smul: '\\E[4m'}}
    assert.equal(line({...target, terminfo: item}).action.text, 'underline.single')
  }
  assert.equal(line({...target, role: 'machine'}).action.text, 'reroute')
  assert.equal(line({...target, output: {kind: 'pipe'}}).action.text, 'plain')
  assert.equal(line({...target, formatter: {[op]: 'strip', 'underline.single': 'strip'}}).action.text, 'plain')
})

test('E50 • only a bound display template refines this attachment', () => {
  const session = createSession({output, scope, path: path(tmux('styled'))})
  const name = {kind: 'capability', name: 'Smulx'}
  const reply = {...name, status: 'value', valueHex: '5c455b343a25703125646d'}
  session.declare(reply, {responder: 0})
  session.declare(reply, 1)
  assert.equal(session.snapshot().check(op).support, 'unknown')
  session.declare(reply, {responder: 1})
  session.inject({...name, status: 'refused'}, 1)
  const before = session.snapshot()
  assert.equal(before.readUnbound(name, 1).reply.status, 'refused')
  assert.equal(before.check(op).reasons[0].rule, 'reply.Smulx')
  assert.ok(!JSON.stringify(before.explain(op)).includes(reply.valueHex))
  session.attach({output})
  assert.equal(session.snapshot().check(op).support, 'unknown')
  assert.equal(before.check(op).support, 'supported')
})

test('Scoped observations still govern an inferred shape, including conflicts and corrections', () => {
  const claim = {scope, operation: op, when: 'before', kind: 'support', source: 'host', value: false}
  const target = {build, output, scope, observations: [claim]}
  const view = snapshot(target)
  assert.equal(view.check(op).action.text, 'underline.single')
  const replacement = {...claim, value: true}
  assert.equal(view.correctFor(op, 0, replacement).check(op).action.kind, 'use')
  assert.equal(line({...target, observations: [claim, replacement]}).support, 'conflict')
})
