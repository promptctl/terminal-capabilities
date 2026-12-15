import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, planText, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'widget', recipient: 'panel', generation: 1}
const claim = (operation, value = true) => ({scope, source: 'measurement', when: 'before', kind: 'support', operation, value})
const destination = {scope, output: {kind: 'browser'}, env: {COLORTERM: 'truecolor'}}
const decide = (observations, value = 'auto', extra) => snapshot({...destination, observations,
  colour: {source: 'call', value}, ...extra})

test('F58 • indexed translation keeps the request and profile independently explainable', () => {
  const translated = [claim('colour.rgb', false), claim('colour.indexed'), claim('colour.basic')]
  for (const request of ['rgb', 'auto']) {
    const view = decide(translated, request)
    const answer = view.check('colour')
    assert.equal(answer.requested, request)
    assert.equal(answer.inferred, 'rgb')
    assert.equal(answer.action.encoding, 'indexed')
    assert.equal(answer.encodings[0].support, 'unsupported')
    assert.equal(answer.encodings[0].blocked, true)
    assert.deepEqual(view.explain('colour').before, [0, 1, 2])
    assert.deepEqual(view.explain('colour').discarded, [])
    assert.deepEqual(answer.encodings[0].reasons[0].evidence, [0])
    const corrected = view.correct(0, claim('colour.rgb'))
    assert.equal(corrected.check('colour').action.encoding, 'rgb')
    assert.equal(corrected.explain('colour').corrections[0].previous.index, 0)
    assert.equal(corrected.explain('colour').original.action.encoding, 'indexed')
  }
  assert.equal(decide(translated, 'basic').check('colour').action.encoding, 'basic')
  assert.equal(decide([translated[0]], 'rgb').check('colour').action.text, 'plain')
  assert.equal(decide([...translated, claim('colour.rgb')], 'rgb').check('colour').action.encoding, 'indexed')
  assert.equal(decide(translated, 'rgb', {formatter: {'colour.indexed': 'escape'}})
    .check('colour').action.encoding, 'basic')
  assert.equal(decide([claim('colour.indexed')], 'auto', {env: {}}).check('colour').action.encoding, 'indexed')
  assert.equal(decide([claim('colour.rgb')], 'never').check('colour').action.text, 'plain')
  assert.equal(decide([]).check('colour').encodings[0].support, 'unknown')
})

test('F61 • mixed content, wrapped copy and unknown visual properties remain independent', () => {
  const sample = '[Aب12سZ]'
  for (const run of Object.values(record('evidence/E57.json').runs)) {
    const observations = [claim('text.selection', run.mixed.selection === sample),
      claim('text.copy', run.mixed.copied === sample)].map(row => ({...row, sample}))
    const input = capture({...destination, observations})
    const advice = planText(input, sample)
    assert.deepEqual(advice.action, {kind: 'preserve', text: sample})
    assert.ok(advice.copy.usable && advice.selection.usable)
    for (const field of ['decode', 'glyph', 'shaping', 'bidi']) assert.equal(advice[field].support, 'unknown')
    assert.equal(planText(input, sample + '!').copy.support, 'unknown')
  }
})

test('Only an explicitly replaceable symbol chooses printable ASCII on uncertainty', () => {
  const sample = '✓', critical = {ascii: '[OK]'}
  const decode = {...claim('text.decode'), sample}
  const glyph = {...claim('text.glyph'), sample}
  const view = decide([decode, glyph])
  assert.equal(planText(view.input, sample, critical).action.text, sample)
  assert.equal(planText(view.input, '✔', critical).action.text, '[OK]')
  assert.equal(planText(view.input, '✔').action.text, '✔')
  assert.throws(() => view.correct(1, {...glyph, sample: '✔'}), /preserve/)
  assert.throws(() => decide([claim('text.glyph')]), /exact sample/)
  assert.throws(() => planText(view.input, sample, {ascii: '✔'}), /ASCII/)
  for (const input of [decide([decode, {...glyph, scope: {...scope, generation: 0}}]),
    decide([decode, glyph, {...glyph, value: false}]), decide([decode, glyph], 'auto', {glyph: 'ascii'})]) {
    assert.equal(planText(input.input, sample, critical).action.kind, 'ascii')
  }
  assert.equal(planText(capture({...destination, role: 'machine'}), sample, critical).action.kind, 'reroute')
})
