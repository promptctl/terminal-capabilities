import test from 'node:test'
import assert from 'node:assert/strict'
import {catalogue, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const raw = record('evidence/E102.json')
const build = {product: 'xterm.js', version: '6.0.0'}
const scope = {target: 'out', generation: 1, recipient: 'screen'}
const direct = {output: {kind: 'tty'}, build, scope}
const tint = 'underline.colour', reset = 'underline.colour.reset', hide = 'underline.reset'

test('F96 • each SGR operation has an independent result, including latent colour after 24', () => {
  const view = snapshot(direct)
  assert.equal(view.check(tint).action.kind, 'use')
  assert.equal(view.check(hide).action.kind, 'use')
  assert.equal(view.check(hide).inference.reset, 'hidden-retains-colour')
  assert.equal(view.check(reset).support, 'unsupported')
  assert.equal(view.check(reset).inference.reset, 'stored-white')
  const id = view.check(reset).inference.rules[0].id
  const revised = snapshot(direct, catalogue(undefined, [{rule: id}]))
  assert.equal(revised.check(reset).support, 'unknown')
  assert.equal(revised.check(reset).inference.reset, undefined)
  assert.deepEqual(revised.check(tint), view.check(tint))
  assert.deepEqual(revised.check(hide), view.check(hide))
  assert.equal(snapshot(direct, catalogue(undefined, ['F95'])).check(tint).action.kind, 'use')
})

test('shape templates and foreground depth cannot establish tint. Opting out preserves cleanup', () => {
  const terminfo = {term: 'local', origin: 'db', status: 'found', values: {Smulx: '\\E[4:%p1%dm'}}
  const env = {TERM: 'local', COLORTERM: 'truecolor'}
  const view = snapshot({...direct, build: {...build, version: '6.0.1'}, env, terminfo})
  assert.equal(view.check('underline.curly').support, 'supported')
  for (const op of [tint, reset, hide]) assert.equal(view.check(op).support, 'unknown')
  const off = snapshot({...direct, env: {NO_COLOR: '1'}})
  assert.equal(off.check(tint).action.kind, 'fallback')
  assert.equal(off.check('underline.single').action.kind, 'use')
  assert.equal(off.check(hide).action.kind, 'use')
  const denial = {scope, operation: tint, when: 'before', kind: 'support', source: 'host', value: false}
  assert.equal(snapshot({...direct, observations: [denial]}).check(tint).action.kind, 'fallback')
})

test('E102 • the RGB list changes in tmux and Screen removes the existing line', () => {
  for (const host of ['tmux', 'styled', 'screen']) {
    const [term, , , features] = raw.rows.find(r => r.host === host).writer.before?.split('|') ?? []
    const hop = host === 'screen' ? {kind: host, version: '4.00.03', profile: 'E04'}
      : {kind: 'tmux', client: {version: raw.tmux, term, binary: raw.binaries.tmux, features, visible: true}}
    const view = snapshot({...direct, path: {hops: [hop], end: 'display'}})
    const step = view.explain(tint).delivery.steps[0]
    assert.equal(step.effect ?? step.kind, {screen: 'foreground-and-line-reset',
      tmux: 'blocked', styled: 'line-rgb-rewritten'}[host])
    assert.equal(view.check(tint).action.kind, 'fallback')
    assert.equal(view.check(hide).action.kind, 'use')
  }
})

test('E04 and actual client readbacks share reset and rewrite rules. Withdrawals reach both', () => {
  for (const usstyle of [true, false]) {
    const hop = {kind: 'tmux', profile: 'E04', version: '3.8a', hyperlinks: true, usstyle}
    const target = {...direct, path: {end: 'display', hops: [hop]}}
    const view = snapshot(target)
    assert.equal(view.explain(reset).delivery.outcome, usstyle ? 'delivered' : 'unknown')
    assert.equal(view.explain(tint).delivery.outcome, usstyle ? 'transformed' : 'blocked')
    const revised = snapshot(target, catalogue(undefined, ['F96']))
    for (const op of [tint, hide, reset]) assert.equal(revised.explain(op).delivery.outcome, 'unknown')
  }
})

test('An extension can supply an effect independently of its finding name', () => {
  const findings = [{finding: 'F96', method: 'other', question: 'other', evidence: 'other'}]
  const client = {version: '3.9', binary: 'b', visible: true, term: 'xterm-256color', features: 'usstyle'}
  const target = {...direct, path: {end: 'display', hops: [{kind: 'tmux', client}]}}
  const rule = {id: 'local', finding: 'F96', product: 'tmux', version: '3.9', feature: tint, supported: true}
  const check = change => snapshot(target, catalogue({findings, rules: [{...rule, ...change}]})).explain(tint)
  assert.equal(check({}).delivery.outcome, 'delivered')
  assert.equal(check({supported: false, effect: 'line-rgb-rewritten'}).delivery.outcome, 'transformed')
  assert.throws(() => check({effect: 'stored-white'}), /Incompatible operation effect/)
})

test('The recorded profiles and explicit client use the same shape evidence', () => {
  const screen = {kind: 'screen', profile: 'E04', version: '4.00.03'}
  const tmux = {kind: 'tmux', profile: 'E04', version: '3.8a', hyperlinks: true, usstyle: true}
  const build = {product: 'screen', version: screen.version}
  assert.equal(snapshot({...direct, build}).check(hide).support, 'unknown')
  for (const hop of [tmux, screen]) {
    const target = {...direct, path: {hops: [hop], end: 'display'}}
    const view = snapshot(target, catalogue(undefined, ['F95']))
    assert.equal(view.explain('underline.double').delivery.outcome, 'unknown')
    assert.equal(view.check(hide).action.kind, 'use')
  }
})
