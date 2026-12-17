import assert from 'node:assert/strict'
import test from 'node:test'
import {check, snapshot, planAudience} from 'terminal-capabilities'

const scope = {target: 'stdout', generation: 2, recipient: 'screen'}
const writer = {output: {kind: 'tty'}, scope, env: {TERM: 'lab'}}
const bits = (value, basis = 'unforced') => ({operation: 'colour', source: 'host', kind: 'depth', when: 'before',
  value, basis, scope})
const describe = values => ({status: 'found', origin: 'secret', term: 'lab', values})
const level = (values, rest = {}) => check('colour', {...writer, terminfo: describe(values), ...rest})

test('local direct hints use typed, current entries and keep templates private', () => {
  for (const fields of [{colors: 16777216}, {RGB: true}, {Tc: true}, {RGB: 8}, {RGB: '8/8/8'},
    {setrgbf: 'secret', setrgbb: 'secret'}]) {
    const result = level({colors: 256, ...fields})
    assert.equal(result.inferred, 'rgb')
    assert.equal(result.action.encoding, 'rgb')
    assert.match(result.depth.source, /^terminfo\./)
  }
  for (const fields of [{RGB: '8/7/8'}, {Tc: 'true'}, {RGB: 1}, {RGB: 'secret'}, {setrgbf: 'secret'},
    {Tc: {status: 'cancelled'}}, {setrgbf: '', setrgbb: 'secret'}]) {
    assert.equal(level({colors: 256, ...fields}).inferred, 'indexed')
  }
  const terminfo = {...describe({RGB: 'secret', colors: 16}), corrections: {RGB: '8/8/8'}}
  const result = snapshot({...writer, terminfo}).explain('colour')
  assert.equal(result.terminfo.RGB.original, 'invalid')
  assert.equal(result.terminfo.RGB.result, 'full')
  assert.equal(result.advice.inferred, 'rgb')
  assert.doesNotMatch(JSON.stringify(result), /secret/)
  assert.equal(level({Tc: true}, {env: {TERM: 'other'}}).inferred, 'unknown')
})

test('host reports attach to one current writer and can be challenged without changing intent', () => {
  const input = bits(8)
  const view = snapshot({...writer, env: {FORCE_COLOR: '3'}, observations: [
    input, bits(24), {...bits(1), scope: {...scope, generation: 1}},
    {...bits(1), scope: {...scope, target: 'stderr'}}, bits(1, 'effective')
  ]})
  input.value = 1
  const result = view.explain('colour')
  assert.equal(result.advice.inferred, 'indexed')
  assert.equal(result.advice.requested, 'rgb')
  assert.equal(result.advice.action.encoding, 'indexed')
  assert.equal(result.advice.depth.disagreement, true)
  assert.deepEqual(result.advice.depth.readings, [0, 1])
  assert.deepEqual(result.advice.depth.effective, [4])
  assert.deepEqual(result.discarded, [2, 3])
  const fixed = view.correctFor('colour', 0, bits(24)).explain('colour')
  assert.equal(fixed.advice.action.encoding, 'rgb')
  assert.equal(fixed.original.action.encoding, 'indexed')
  assert.equal(fixed.evidence[4].basis, 'effective')
  assert.equal(check('colour', {...writer, observations: [bits(24, 'effective')]}).inferred, 'unknown')
  assert.equal(level({Tc: true}, {observations: [bits(1)]}).action.text, 'plain')
  for (const item of [bits(0), bits(2), bits(24, 'invalid'), {...bits(4), operation: 'motion'}]) {
    assert.throws(() => snapshot({...writer, observations: [item]}), TypeError)
  }
})

test('a writer refusal and a disabled colour operation survive forcing and correction', () => {
  const text = {operation: 'text', scope, source: 'writer', kind: 'support', when: 'before', value: true}
  const view = snapshot({...writer, observations: [text], env: {FORCE_COLOR: '3'}})
  assert.equal(view.check('colour').action.encoding, 'rgb')
  assert.equal(view.correctFor('colour', 0, {...text, value: false}).check('colour').action.text, 'reroute')
  for (const [kind, value] of [['state', 'disabled'], ['preference', 'never']]) {
    const observations = [{...text, operation: 'colour', kind, value}]
    assert.equal(check('colour', {...writer, observations, env: {FORCE_COLOR: '3'}}).action.text, 'plain')
  }
})

test('per-encoding evidence outranks the estimate within the requested bound', () => {
  const support = (operation, value) => ({operation, value, kind: 'support', when: 'before', source: 'measurement', scope})
  for (const value of ['auto', 'minimum', 'rgb', 'basic']) {
    const observations = [bits(8), support('colour.rgb', true), support('colour.indexed', false)]
    const result = check('colour', {...writer, observations, colour: {source: 'call', value}})
    assert.equal(result.action.encoding, value === 'basic' ? 'basic' : 'rgb')
  }
  const terminfo = {...describe({colors: 256, setrgbf: 'secret', setrgbb: 'secret'}),
    corrections: {setrgbf: {status: 'cancelled'}}}
  const report = snapshot({...writer, terminfo}).explain('colour')
  assert.equal(report.advice.inferred, 'indexed')
  assert.deepEqual(report.terminfo.setrgbf, {original: 'template', corrected: true, result: 'cancelled'})
  assert.doesNotMatch(JSON.stringify(report), /secret/)
})

test('a declared level owns its reason and a machine sink refuses coloured broadcasts', () => {
  const view = snapshot({...writer, observations: [bits(4)], depth: 'rgb', overlap: 'machine'})
  const reason = name => view.check('colour').reasons.find(r => r.rule === name)
  assert.deepEqual(reason('depth.declared').evidence, [])
  assert.deepEqual(reason('depth.disagreement').evidence, [0])
  for (const operation of ['colour', 'colour.rgb', 'colour.indexed', 'colour.basic']) {
    const result = planAudience({operation, reply: 'none', payload: Buffer.from('styled')},
      [{input: view.input, endpoint: 'supported', channel: 'paired'}], true)
    assert.equal(result.action, 'decline')
  }
})

test('a raw estimate can be disproven and the request cannot rewrite support', () => {
  const measured = {operation: 'colour.rgb', value: true, kind: 'support', source: 'measurement', scope, when: 'before'}
  for (const observations of [[measured], [bits(1), measured], [bits(8), measured]]) {
    for (const value of ['auto', 'minimum', 'rgb', 'basic']) {
      const answer = check('colour', {...writer, observations, colour: {source: 'flag', value}})
      assert.equal(answer.support, 'supported')
      if (value !== 'basic') assert.equal(answer.action.encoding, 'rgb')
      if (observations.length > 1) assert.equal(answer.depth.disagreement, true)
    }
  }
})

test('declining a measured encoding changes eligibility alone', () => {
  const rgb = {scope, operation: 'colour.rgb', when: 'before', source: 'host', kind: 'support', value: true}
  const observations = [bits(1), rgb, {...rgb, kind: 'preference', value: 'never'}]
  const result = check('colour', {...writer, observations})
  assert.equal(result.depth.disagreement, true)
  assert.equal(result.support, 'supported')
  assert.equal(result.action.text, 'plain')
})

test('a disabled measurement cannot displace an independent usable depth', () => {
  const rgb = {scope, operation: 'colour.rgb', when: 'before', source: 'host', kind: 'support', value: true}
  const policy = {...rgb, kind: 'preference', value: 'never'}
  for (const value of [false, true]) {
    const result = check('colour', {...writer, observations: [bits(8), policy, {...rgb, value}]})
    assert.equal(result.action.encoding, 'indexed')
    assert.equal(result.depth.disagreement, value)
  }
  assert.equal(check('colour', {...writer, observations: [policy, rgb]}).action.text, 'plain')
  for (const inputs of [{depth: 'basic', observations: [rgb]}, {observations: [bits(24), {...rgb, value: false}]}]) {
    const report = check('colour', {...writer, ...inputs})
    assert.deepEqual(report.reasons.find(r => r.rule === 'depth.disagreement').evidence,
      inputs.depth ? [0] : [0, 1])
  }
})
