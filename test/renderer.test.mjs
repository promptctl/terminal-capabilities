import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, detectGeometry, watchLayout} from 'terminal-capabilities'

const grid = {id: 'editor', columns: 16, rows: 9}
const geometry = () => detectGeometry({kind: 'browser', ...grid})
const text = 'AאבZ'
const reference = [1, 3, 2, 4]
const verdict = (renderer, input) => {
  const watch = watchLayout(geometry, () => ({renderer: {grid, font: 'face', ...renderer}, text: input}))
  const view = watch.current
  watch.close()
  return view.planText
}

test('nominal coverage and resolved runs are separate from decoding, width and copy', () => {
  const glyphs = {x: 91, س: null, '💡': 8}
  const plan = verdict({glyphs, samples: [{text: 'x', decoded: 'x', resolvedGlyphs: [0]},
    {text: 'س', decoded: 'س', resolvedGlyphs: [72]}, {text, decoded: 'A', selection: text, copied: text + '\n'}]})
  glyphs.x = null
  assert.equal(plan('x').fontGlyph, 91)
  assert.equal(plan('x').glyph.support, 'unsupported')
  assert.equal(plan('x', {ascii: 'X'}).action.text, 'X')
  assert.equal(plan('س').fontGlyph, null)
  assert.equal(plan('س', {ascii: '?'}).action.kind, 'preserve')
  assert.equal(plan('💡').glyph.support, 'supported')
  assert.equal(plan('💡', {ascii: 'hint'}).action.cause, 'text.decode')
  const mixed = plan(text)
  assert.equal(mixed.decode.support, 'unsupported')
  assert.equal(mixed.selection.support, 'supported')
  assert.equal(mixed.copy.support, 'unsupported')
  assert.equal(mixed.action.text, text)
  assert.equal(mixed.bidi.support, 'unknown')
  assert.equal(mixed.shaping.support, 'unknown')
  assert.throws(() => verdict({glyphs: {ab: 1}}), /one character/)
  assert.throws(() => verdict({samples: [{text, resolvedGlyphs: [-1]}]}), /glyph IDs/)
})

test('distinguishable references are required for each visual operation', () => {
  function check(observed, positions, contrast = 'separate', expected = reference, font = 'f') {
    const plan = verdict({font, samples: [{text, selection: text, shaping: {observed, reference: 'joined', contrast},
      bidi: {positions, reference: expected}}]})
    const result = plan(text)
    assert.equal(result.selection.support, 'supported')
    assert.equal(plan(text + '!').selection.support, 'unknown')
    return [result.shaping.support, result.bidi.support]
  }
  assert.deepEqual(check('joined', [0, 20, 10, 32]), ['supported', 'supported'])
  assert.deepEqual(check('separate', [0, 5, 10, 32]), ['unsupported', 'unsupported'])
  assert.deepEqual(check('other', [15, 10, 5, 0]), ['unknown', 'unknown'])
  assert.deepEqual(check('other', [0, 5, 5, 10]), ['unknown', 'unknown'])
  assert.deepEqual(check('joined', reference, 'joined', [1, 2, 3, 4]), ['unknown', 'unknown'])
  assert.deepEqual(check('joined', reference, 'separate', reference, ''), ['unknown', 'unknown'])
})

test('font refresh at the same size retires old data without touching another editor', () => {
  let context = {id: grid.id, font: 'A', providers: []}
  let renderer = {grid, font: 'A', glyphs: {x: 91}, samples: [{text: 'x', decoded: 'x'}]}
  const profile = () => ({context, renderer})
  const left = watchLayout(geometry, profile), right = watchLayout(geometry, profile)
  const held = left.current
  context = {...context, font: 'B'}
  left.refresh()
  assert.equal(left.current.planText('x').glyph.support, 'unknown')
  assert.equal(left.current.planText('x').decode.support, 'unknown')
  renderer = {...renderer, font: 'B', glyphs: {x: null}}
  left.refresh()
  assert.equal(left.current.planText('x').fontGlyph, null)
  assert.equal(left.current.planText('x', {ascii: '?'}).action.cause, 'text.glyph')
  assert.equal(held.planText('x').fontGlyph, 91)
  assert.equal(right.current.planText('x').fontGlyph, 91)
  renderer = {...renderer, grid: {...grid, columns: 17}}
  left.refresh()
  assert.equal(left.current.planText('x').decode.support, 'unknown')
  left.close()
  right.close()
})

test('observed text cannot erase a contradiction or override writer policy', () => {
  const scope = {recipient: grid.id, target: 'widget', generation: 1}
  const target = {scope, output: {kind: 'browser'}, observations: [
    {scope, operation: 'text.glyph', sample: 'x', kind: 'support', source: 'host', when: 'before', value: false}
  ]}
  const renderer = {glyphs: {x: 91}, samples: [{text: 'x', decoded: 'x'}]}
  const answer = verdict(renderer, capture(target))('x', {ascii: '?'})
  assert.equal(answer.glyph.support, 'conflict')
  assert.equal(answer.action.cause, 'text.glyph')
  assert.deepEqual(answer.glyph.before.map(index => answer.observations[index].source), ['host', 'provider'])
  const foreign = verdict(renderer, capture({scope: {...scope, recipient: 'other'}, output: target.output}))
  assert.equal(foreign('x').decode.support, 'unknown')
  assert.equal(foreign('x').glyph.support, 'unknown')
  const blocked = verdict(renderer, capture({...target, role: 'machine'}))('x', {ascii: '?'})
  assert.equal(blocked.action.kind, 'reroute')
})
