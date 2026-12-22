import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, detectGeometry, inspectEndpoint, watchLayout} from 'terminal-capabilities'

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

test('a named browser or forwarded recipient binds the measurements even without a capture scope', () => {
  const widget = {columns: 16, rows: 9}
  const direct = inspectEndpoint({platform: 'browser', direction: 'output', handle: 'right', widget}).output
  const pipe = inspectEndpoint({platform: 'posix', direction: 'output', handle: 'out', transport: 'pipe',
    destination: {kind: 'widget', handle: 'right', widget}}).output
  for (const output of [direct, pipe]) {
    const renderer = {grid, font: 'A', glyphs: {x: 91}, samples: [{text: 'x', decoded: 'x', copied: 'x'}]}
    const foreign = verdict(renderer, capture({output}))('x', {ascii: '?'})
    assert.equal(foreign.action.text, '?')
    assert.equal(foreign.copy.support, 'unknown')
    const layout = watchLayout(output, () => ({renderer}))
    assert.equal(layout.current.planText('x').glyph.support, 'unknown')
    renderer.grid = {...grid, id: 'right'}
    layout.refresh()
    assert.equal(layout.current.planText('x').glyph.support, 'supported')
    layout.close()
  }
})

test('a complete empty run, missing coordinates and changing sample accessors cannot invent positive evidence', () => {
  let reads = 0
  const plan = verdict({glyphs: {'✓': 42}, samples: [
    {text: '✓', decoded: '✓', resolvedGlyphs: []},
    {text, bidi: {positions: [1, 3, 2, ,], reference}},
    {get text() { return ++reads === 1 ? 'z' : 'q' }, decoded: 'z', resolvedGlyphs: [4]}
  ]})
  assert.equal(plan('✓', {ascii: 'OK'}).action.text, 'OK')
  assert.equal(plan(text).bidi.support, 'unknown')
  assert.equal(plan('z').decode.support, 'supported')
  assert.equal(plan('q').glyph.support, 'unknown')
  assert.equal(reads, 1)
})

test('policy limits usability without erasing the underlying observation', () => {
  const scope = {target: 'widget', recipient: grid.id, generation: 1}
  for (const field of ['glyph', 'decode']) {
    for (const [kind, value] of [['preference', 'never'], ['state', 'disabled']]) {
      const input = capture({scope, output: {kind: 'browser'}, observations: [
        {scope, source: 'host', when: 'before', operation: 'text.' + field, sample: '✓', kind, value}
      ]})
      const plan = verdict({glyphs: {'✓': 42}, samples: [{text: '✓', decoded: '✓'}]}, input)
      const result = plan('✓', {ascii: 'OK'})
      assert.equal(result[field].support, 'supported')
      assert.equal(result[field].usable, false)
      assert.equal(result[field].blocks[0].rule, 'operation.disabled')
      assert.equal(result.action.text, 'OK')
      assert.equal(plan('✓').action.text, '✓')
    }
  }
})

test('a measured width cannot follow a widget replacement with identical dimensions', () => {
  let handle = 'one'
  let samples = [{text: 'x', cells: 1}]
  const layout = watchLayout(() => detectGeometry(inspectEndpoint({platform: 'browser', direction: 'output', handle,
    widget: {columns: 16, rows: 9}}).output), () => ({samples,
    context: {id: 'editor', font: 'face', providers: [{name: 'single', version: '1', measure: s => s.length}]}}))
  assert.equal(layout.current.width.measure('x').action, 'fit')
  handle = 'two'
  samples = undefined
  layout.refresh()
  assert.equal(layout.current.width, undefined)
  layout.close()
})
