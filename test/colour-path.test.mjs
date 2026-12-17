import assert from 'node:assert/strict'
import test from 'node:test'
import {check, snapshot, tracePath} from 'terminal-capabilities'

const writer = {output: {kind: 'pipe'}, env: {TERM: 'xterm-256color', COLORTERM: 'truecolor'}}
const pager = {kind: 'less', version: '668', options: ['-FRX'], output: 'tty'}
const cube = {kind: 'quantize', palette: 'xterm-256'}
const target = (hops, extra) => ({...writer, path: {hops, end: 'display'}, ...extra})
const decide = (hops, extra) => check('colour', target(hops, extra))
const force = {colour: {value: 'rgb', source: 'call'}}

test('F90 • launch facts distinguish two human pipes with the same environment', () => {
  assert.equal(check('colour', writer).action.text, 'plain')
  assert.equal(decide([pager]).action.encoding, 'rgb')
  const options = ['-F', '-R', '-X']
  const view = snapshot(target([{...pager, options}]))
  options.pop()
  options.pop()
  assert.equal(view.check('colour').action.encoding, 'rgb')
  const report = snapshot(target([{...pager, options}])).explain('colour')
  assert.equal(report.advice.action.text, 'plain')
  assert.equal(report.delivery.steps[0].kind, 'blocked')
  assert.equal(report.delivery.steps[0].source, 'less')
  for (const facts of [{version: '667'}, {output: 'redirected'}, {options: 'unknown'},
    {options: ['-PsecretR']}, {options: ['-r']}, {options: ['-R', '+R']}]) {
    const result = snapshot(target([{...pager, ...facts}], force)).explain('colour')
    assert.equal(result.advice.action.cause, 'path.unknown')
    assert.doesNotMatch(JSON.stringify(result), /secret/)
  }
  assert.equal(decide([pager], {env: {...writer.env, CI: '1'}}).action.cause, 'sink.ci')
  assert.equal(decide([pager], {output: {kind: 'file'}}).action.text, 'plain')
})

test('whole-colour stripping wins over a finer preserve while plain text still arrives', () => {
  const view = snapshot(target([pager], {...force, formatter: {colour: 'strip', 'colour.rgb': 'preserve'}}))
  assert.deepEqual(view.check('colour').action, {kind: 'fallback', text: 'plain', cause: 'formatter.strip'})
  assert.equal(view.check('text').action.kind, 'write')
  for (const {blocked, delivery, depth} of view.check('colour').encodings) {
    assert.ok(blocked)
    assert.equal(delivery.at, 'formatter')
    assert.equal(tracePath(view.input, 'colour.' + depth).outcome, 'blocked')
  }
  for (const isolation of [{role: 'machine'}, {overlap: 'machine'}, {formatter: {text: 'strip'}}]) {
    assert.equal(decide([pager], {...force, ...isolation}).action.text, 'reroute')
  }
})

test('the converter gets the surviving encoding while the report keeps the initial estimate', () => {
  const scope = {target: 'stderr', recipient: 'less', generation: 1}
  const indexed = {kind: 'support', operation: 'colour.indexed', scope, value: false, source: 'host', when: 'before'}
  for (const hops of [[cube, pager], [pager, cube]]) {
    const result = decide(hops)
    assert.equal(result.inferred, 'rgb')
    assert.equal(result.requested, 'auto')
    assert.equal(result.action.encoding, 'indexed')
    assert.equal(result.encodings[0].delivery.outcome, 'transformed')
    assert.equal(result.encodings[1].delivery.outcome, 'delivered')
    assert.equal(result.encodings[1].support, 'unknown')
    assert.ok(result.reasons.some(r => r.rule === 'colour.quantized'))
    assert.equal(decide(hops, force).action.encoding, 'indexed')
    assert.equal(decide(hops, {depth: 'basic'}).action.encoding, 'basic')
    assert.equal(decide(hops, {depth: 'none', ...force}).action.text, 'plain')
    assert.equal(decide(hops, {colour: {source: 'call', value: 'basic'}}).action.encoding, 'basic')
    const view = snapshot(target(hops, {scope, observations: [indexed]}))
    const amended = view.correctFor('colour', 0, {...indexed, value: true}).explain('colour')
    assert.equal(amended.original.action.text, 'plain')
    assert.equal(amended.advice.action.encoding, 'indexed')
    assert.equal(decide(hops, {scope, observations: [{...indexed, scope: {...scope, generation: 0}}]}).action.encoding, 'indexed')
  }
  for (const gap of [{kind: 'unknown'}, {...pager, options: ['-FX']},
    {kind: 'layer', handles: {colour: 'native', text: 'native', 'colour.indexed': 'blocked'}}]) {
    for (const hops of [[gap, cube, pager], [cube, gap, pager]]) assert.equal(decide(hops, force).action.text, 'plain')
  }
  assert.equal(decide([pager]).action.encoding, 'rgb')
  assert.throws(() => decide([{...cube, palette: 'unknown'}]), TypeError)
  assert.throws(() => decide([{...pager, options: '-R'}]), TypeError)
})

test('stage capture uses each indexed argument and palette once and keeps definite refusals', () => {
  let reads = 0
  const one = {kind: 'quantize', get palette() { return ++reads === 1 ? 'xterm-256' : 'secret' }}
  const options = ['-FX']
  options[Symbol.iterator] = function * () { yield '-FRX' }
  const view = snapshot(target([one, {...pager, options}]))
  assert.equal(view.check('colour').action.text, 'plain')
  assert.equal(reads, 1)
  assert.doesNotMatch(JSON.stringify(view.explain('colour')), /secret/)
  const mixed = snapshot(target([pager], {formatter: {colour: 'unknown', 'colour.rgb': 'strip'}}))
  assert.equal(tracePath(mixed.input, 'colour.rgb').outcome, 'blocked')
})

test('each encoding can have a known route even when the layer omits an umbrella declaration', () => {
  const hop = {kind: 'layer', handles: {text: 'native', 'colour.rgb': 'native', 'colour.indexed': 'native'}}
  assert.equal(decide([hop, pager]).action.encoding, 'rgb')
  assert.equal(decide([hop, cube, pager]).action.encoding, 'indexed')
  assert.equal(decide([{...hop, overrides: {colour: 'blocked'}}, pager]).action.text, 'plain')
})

test('a measured RGB source can be converted without an environment hint', () => {
  const scope = {target: 'stderr', recipient: 'terminal', generation: 1}
  const rgb = {kind: 'support', operation: 'colour.rgb', scope, value: true, source: 'host', when: 'before'}
  const input = {output: {kind: 'tty'}, env: {}, scope, observations: [rgb]}
  assert.equal(decide([cube], input).action.encoding, 'indexed')
  const layer = {kind: 'layer', handles: {text: 'native', 'colour.rgb': 'native'}, overrides: {colour: 'blocked'}}
  const blocked = snapshot(target([layer, pager]))
  assert.equal(tracePath(blocked.input, 'colour.rgb').outcome, 'blocked')
  assert.equal(blocked.check('colour').encodings[0].blocked, true)
  const closed = {kind: 'layer', handles: {text: 'native', 'colour.basic': 'blocked',
    'colour.rgb': 'blocked', 'colour.indexed': 'blocked'}}
  assert.equal(decide([closed, pager]).action.cause, 'colour.no-encoding')
})

test('measurement precedes conversion under force, without inventing a source on refusal', () => {
  const scope = {target: 'tty', recipient: 'panel', generation: 2}
  const rgb = {operation: 'colour.rgb', kind: 'support', value: true, scope, when: 'before', source: 'measurement'}
  const writer = {output: {kind: 'tty'}, scope}
  for (const value of [1, 4]) {
    const observations = [rgb, {operation: 'colour', kind: 'depth', basis: 'unforced', value,
      scope, source: 'host', when: 'before'}]
    for (const env of [{}, {FORCE_COLOR: '3'}, {FORCE_COLOR: '2'}]) {
      assert.equal(decide([cube], {...writer, observations, env}).action.encoding, 'indexed')
    }
  }
  assert.equal(decide([cube], {...writer, observations: [{...rgb, value: false}]}).action.text, 'plain')
})

test('unknown spans preserve later barriers and report only relevant missing paths', () => {
  const direct = {...writer, output: {kind: 'tty'}}
  assert.deepEqual(check('colour', {...direct, path: 'unknown'}).action,
    check('colour', {...direct, path: {hops: [], end: 'unknown'}}).action)
  const blocked = snapshot(target([{...pager, options: ['-FX']}], {formatter: {colour: 'unknown'}}))
  assert.equal(blocked.explain('colour').delivery.outcome, 'blocked')
  const layer = {kind: 'layer', handles: {colour: 'native', text: 'native', 'colour.basic': 'blocked'}}
  assert.equal(decide([layer, pager], {colour: {source: 'flag', value: 'basic'}}).action.cause, 'colour.no-encoding')
})
