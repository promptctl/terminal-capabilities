import test from 'node:test'
import assert from 'node:assert/strict'
import {planFrame, snapshot, planSpan, assessActivation} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'output', recipient: 'surface', generation: 1}
const current = {scope, row: 1, start: 2, end: 6, label: 'there', uri: 'https://example.org/one',
  frame: 1, provider: 'private-handler', registration: 2, encoding: 'osc8'}
const target = {output: {kind: 'browser'}, scope, build: {product: 'xterm.js', version: '6.0.0'}}
const hit = {provider: current.provider, registration: 2, uri: current.uri, accepted: true}
const gestures = Array.from({length: 7}, (_, n) => ({row: 1, column: n+1, callbacks: n && n !== 6 ? [hit] : []}))
const observed = {subject: current, gestures}
const evidence = {current, observed}
const plan = (activation, change = {}) => planSpan(snapshot({...target, ...change}), {ownsStyle: true, activation})

test('a future row cannot inherit an exact click on the displayed row', () => {
  const frame = planFrame([{view:snapshot(target)}], {
    label: current.label, url: current.uri, span:{activation:evidence}
  })
  assert.equal(frame.span.link.text,'include-url')
  assert.equal(frame.address, ' ' + current.uri)
})

test('Only this provider lifetime, label, destination, frame, region and recipient can use the receipt', () => {
  assert.equal(plan(undefined, {activation: 'exact'}).link.text, 'include-url')
  const wrongRow = gestures.map(g => ({...g, row: 2}))
  assert.equal(plan({current, observed: {subject: current, gestures: wrongRow}}).link.text, 'include-url')
  const exact = plan(evidence)
  assert.equal(exact.link.text, 'linked-label')
  for (const change of [{registration: 3}, {provider: 'new'}, {label: 'other'}, {frame: 2},
    {uri: 'https://example.org/two'}, {encoding: 'plain'}, {end: 5}, {row: 2},
    {scope: {...scope, generation: 2}}]) {
    const result = plan({...evidence, current: {...current, ...change}}, {activation: 'exact'})
    assert.equal(result.activation.status, 'unknown')
    assert.equal(result.link.text, 'include-url')
    assert.equal(result.foreground, exact.foreground)
  }
  for (const secret of [current.uri, current.label, current.provider, scope.recipient]) {
    assert.ok(!JSON.stringify(exact).includes(secret))
  }
  assert.equal(plan(evidence, {path: 'unknown', links: 'always'}).link.text, 'include-url')
  assert.equal(plan(evidence, {links: 'never'}).link.text, 'plain-url')
  assert.equal(plan(evidence, {activation: 'unsafe'}).link.text, 'plain-url')
  assert.equal(plan({current: null}, {links: 'always'}).link.text, 'plain-url')
})

test('One bad hit cannot be cancelled by perfect neighbours or a missing click', () => {
  const withClicks = clicks => plan({current, observed: {subject: current, gestures: clicks}}, {links: 'always'})
  for (let i = 0; i < 7; i++) {
    assert.equal(withClicks(gestures.filter((_, j) => j !== i)).link.text, 'include-url')
    const misplaced = gestures.map((g,j) => j === i ? {...g, callbacks: [{...hit, uri: 'wrong'}]} : g)
    assert.equal(withClicks(misplaced).link.text, 'plain-url')
  }
  assert.equal(withClicks([...gestures, gestures[2]]).activation.status, 'unknown')
  for (const changed of [{registration: 1}, {provider: 'old'}, {region: {row: 2, start: 2, end: 6}}]) {
    assert.equal(withClicks([{row: 1, column: 3, callbacks: [{...hit, ...changed}]}]).activation.status, 'unsafe')
  }
  const declined = gestures.map(g => ({...g, callbacks: g.callbacks.map(h => ({...h, accepted: false}))}))
  assert.equal(withClicks(declined).activation.status, 'unknown')
})

test('E106b • last letter dispatched the previous URI before moving off row', () => {
  const {state, stationary, moved} = record('evidence/E106b.json').visits[13]
  const span = {...current, ...state, encoding: 'plain'}
  const request = samples => ({current: span,
    observed: {subject: span, gestures: samples.map(g => ({row: 1, ...g}))}})
  assert.equal(assessActivation(snapshot(target), request([stationary])).status, 'unsafe')
  const result = plan(request(moved))
  assert.equal(result.activation.status, 'exact')
  assert.equal(result.link.text, 'include-url')
})
