import test from 'node:test'
import assert from 'node:assert/strict'
import {snapshot, planSpan} from 'terminal-capabilities'
import {record} from './records.mjs'

function plan(order, samples) {
  const {registration, row, phase} = samples[0]
  const scope = {target: 'output', recipient: 'widget', generation: phase === 'fresh' ? 2 : 1}
  const view = snapshot({scope, links: 'always', output: {kind: 'browser'},
    build: {product: 'xterm.js', version: '6.0.0'}})
  const current = {scope, row, start: 2, end: 6, label: 'there', frame: 1, ...(row === 1
    ? {provider: 'osc', registration: scope.generation, uri: 'https://example.org/osc', encoding: 'osc8'}
    : {provider: order[1], registration, uri: 'action-'+order[1], encoding: 'plain'})}
  const gestures = samples.map(({column, received}) => ({row, column, callbacks: received.map(hit => ({
    ...hit, accepted: true, region: {row: hit.row, start: hit.start, end: hit.end}
  }))}))
  return planSpan(view, {ownsStyle: true, activation: {current, observed: {subject: current, gestures}}})
}

for (const {order, actions} of record('evidence/E108.json').comparisons) {
  test('E108 • '+order+' retains the URL after a stale provider hit even with links forced', () => {
    const swapped = actions.filter(a => a.phase === 'stationary' && a.row === 2)
    assert.deepEqual(swapped.map(a => a.column), [1,2,3,4,5,6,7])
    for (const sample of swapped) {
      // [LAW:verifiable-goals] Each swap has its own lifetime. Never combine the seven swaps.
      const result = plan(order, [sample])
      const letter = sample.column > 1 && sample.column < 7
      assert.equal(result.activation.status, letter ? 'unsafe' : 'unknown')
      assert.equal(result.link.text, letter ? 'plain-url' : 'include-url')
    }
    for (const phase of ['moved','fresh']) for (const row of [1,2]) {
      const result = plan(order, actions.filter(a => a.phase === phase && a.row === row))
      assert.equal(result.activation.status, 'exact')
      assert.equal(result.link.text, row === 1 ? 'linked-label' : 'include-url')
    }
  })
}

test('Desktop callbacks identify the offered row independently of the click', () => {
  for (const file of ['E109d','E109f']) {
    const {order, actions} = record('evidence/'+file+'.json')
    const samples = actions.filter(a => a.row === 2 && a.phase === 'moved')
    assert.equal(plan(order, samples).activation.status, 'exact')
    // [LAW:verifiable-goals] Only the offered row changes. Columns, provider and destination still match.
    samples[1].received[0].row = 1
    assert.equal(plan(order, samples).link.text, 'plain-url')
  }
})
