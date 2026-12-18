import test from 'node:test'
import assert from 'node:assert/strict'
import {catalogue, planSpan, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const targets = Object.fromEntries(record('evidence/E103c.json').inputs.map(({host, target}) => [host, target]))
const owned = {ownsStyle: true}
const plan = (target, rules) => planSpan(snapshot(target, rules), owned)
const {direct, screen} = targets

test('F97 • each route chooses compatible link, colour, line and cleanup on one writer', () => {
  for (const [host, target] of Object.entries(targets)) {
    const result = plan(target)
    assert.equal(result.kind, 'write')
    assert.equal(result.link.text, host === 'screen' ? 'plain-url' : 'include-url')
    assert.equal(result.link.linkedUnderline, host === 'screen' ? undefined : 'dashed')
    assert.equal(result.foreground, host === 'screen' ? 'basic' : 'indexed')
    assert.equal(result.underline, 'underline.single')
    assert.equal(result.tint, host === 'direct')
    assert.equal(result.reset, 'style.reset')
    assert.ok(Object.isFrozen(result))
  }
  assert.equal(plan({...direct, links: 'never'}).underline, 'underline.curly')
  const other = snapshot({...direct, build: {...direct.build, version: '6.0.1'}})
  assert.equal(planSpan(other, owned).underline, undefined)
  assert.equal(planSpan(other, owned).link.text, 'plain-url')
  assert.equal(snapshot(screen).check('colour').encodings.find(e => e.depth === 'indexed').blocked, true)
  assert.equal(plan(screen, catalogue(undefined, ['F97'])).foreground, undefined)
})

test('An independent correction changes only the dependent style', () => {
  const scope = {target: 'editor', generation: 1, recipient: 'out'}
  const claim = {scope, source: 'host', kind: 'support', operation: 'underline.colour', when: 'before', value: false}
  const view = snapshot({...direct, scope, observations: [claim]})
  const before = planSpan(view, owned)
  const corrected = planSpan(view.correctFor(claim.operation, 0, {...claim, value: true}), owned)
  assert.equal(before.tint, false)
  assert.deepEqual(corrected, {...before, tint: true})
  assert.deepEqual(before, planSpan(view, owned))
})

test('Omit style without ownership, omit unrestorable effects and respect rerouting', () => {
  const nested = planSpan(snapshot(direct))
  for (const key of ['foreground', 'underline', 'reset']) assert.equal(nested[key], undefined)
  assert.equal(nested.tint, false)
  const blocked = snapshot({...direct, formatter: {'style.reset': 'strip'}})
  assert.equal(planSpan(blocked, owned).underline, undefined)
  const limited = planSpan(blocked, {...owned, startsAtDefault: true})
  assert.equal(limited.reset, 'underline.reset')
  assert.equal(limited.tint, false)
  assert.equal(limited.foreground, undefined)
  const noColour = plan({...direct, env: {NO_COLOR: '1'}})
  assert.equal(noColour.foreground, undefined)
  assert.equal(noColour.tint, false)
  assert.equal(noColour.underline, 'underline.single')
  assert.equal(plan({...direct, role: 'machine'}).kind, 'reroute')
  assert.equal(plan({...direct, path: 'unknown'}).reset, undefined)
})

test('An owned span starts clean even with NO_COLOR, and a surviving double is usable alone', () => {
  const clean = plan({...direct, env: {NO_COLOR: '1'}})
  assert.equal(clean.begin, 'style.reset')
  assert.equal(clean.reset, 'style.reset')
  const bare = plan({...direct, env: {NO_COLOR: '1'}}, catalogue(undefined, ['F95']))
  assert.equal(bare.underline, undefined)
  assert.equal(bare.begin, 'style.reset')
  assert.equal(bare.reset, 'style.reset')
  const scope = {target: 'editor', generation: 1, recipient: 'out'}
  const observations = ['underline.curly', 'underline.single'].map(operation =>
    ({operation, scope, source: 'host', kind: 'support', when: 'before', value: false}))
  const double = plan({...direct, scope, observations})
  assert.equal(double.underline, 'underline.double')
  assert.equal(double.link.linkedUnderline, 'dashed')
})
