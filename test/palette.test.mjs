import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, planPalette} from 'terminal-capabilities'
import {record} from './records.mjs'

const output = {kind: 'tty'}
const scope = {target: 'stdout', recipient: 'direct', generation: 1}
const original = {scope, index: 67, rgb: ['1212', '3434', '5656']}
const support = (operation, value = true) => ({scope, operation, when: 'before', kind: 'support', source: 'measurement', value})
const grant = {...support('palette.set'), kind: 'permission', source: 'host', value: 'allow'}
const write = [support('palette.set'), grant]
const pair = [support('palette.push'), support('palette.pop')]
const target = (observations, options = {}) => capture({output, scope, observations, ...options})

test('E54 • an indexed swatch gives no evidence that the caller can edit its palette entry', () => {
  const {direct, translated} = record('evidence/E54.json').runs
  assert.equal(direct.input_hex, translated.input_hex)
  const swatches = route => route.cells.filter(cell => ['R', 'T'].includes(cell.text)).map(cell => cell.fg)
  assert.deepEqual(swatches(direct), [[0x3000000, 0x5e87af], [0x3000000, 0x6087af]])
  assert.deepEqual(swatches(translated), [[0x2000000, 67], [0x2000000, 67]])
  const input = target([grant, support('colour.basic'), support('colour.indexed'), support('colour.rgb', false)],
    {depth: 'rgb', colour: {source: 'call', value: 'indexed'}})
  const plan = planPalette(input, 67, original)
  assert.equal(plan.query.support, 'unknown')
  assert.equal(plan.set.support, 'unknown')
  assert.deepEqual(plan.action, {kind: 'skip', cause: 'support.missing'})
})

test('E55 • only the direct paired stack recovered a custom entry after interruption', () => {
  const {runs} = record('evidence/E55.json')
  for (const [recipient, {host_exit, removed, child}] of Object.entries(runs)) {
    assert.ok(host_exit === 0 && removed && child.restored && child.foreground)
    assert.equal(child.interruption, 'controlled preview interruption')
    const {initial, custom, changed, popped, reset, restored} = child.steps
    const reply = rgb => Buffer.from('\x1b]4;67;rgb:' + rgb + '\x1b\\').toString('hex')
    assert.equal(initial.reply, reply('5f5f/8787/afaf'))
    assert.equal(custom.reply, reply(original.rgb.join('/')))
    assert.equal(changed.reply, reply('abab/cdcd/efef'))
    assert.equal(popped.reply, recipient === 'direct' ? custom.reply : changed.reply)
    assert.equal(reset.reply, initial.reply)
    assert.equal(restored.reply, initial.reply)

    // [LAW:verifiable-goals] A failed round trip cannot locate which half of the pair failed.
    const current = {...scope, recipient}
    const path = recipient === 'direct' ? 'direct' : {end: 'display', hops: [{kind: 'layer',
      handles: {'palette.query': 'native', 'palette.set': 'native', 'palette.reset': 'native'}}]}
    const observations = [...write, support('palette.query'), support('palette.reset'),
      ...(popped.reply === custom.reply ? pair : [])].map(item => ({...item, scope: current}))
    const input = capture({output, scope: current, observations, path})
    const plan = planPalette(input, 67)
    assert.ok(plan.query.usable && plan.set.usable && plan.reset.usable)
    assert.equal(plan.action.kind, recipient === 'direct' ? 'stack' : 'skip')
    const saved = {...original, scope: current}
    assert.deepEqual(planPalette(input, 67, saved).action, {kind: 'restore', original: saved})
  }
})

test('a readable entry, reset or a single stack operation cannot undo a custom preview', () => {
  for (const extra of [[], [pair[0]], [pair[1]]]) {
    const input = target([...write, support('palette.query'), support('palette.reset'), ...extra])
    assert.deepEqual(planPalette(input, 67).action, {kind: 'skip', cause: 'palette.no-rollback'})
  }
  assert.equal(planPalette(target([...write, ...pair]), 67).query.support, 'unknown')
})

test('an exact saved entry belongs to its writer, recipient, generation and index', () => {
  const input = target(write)
  for (const other of [{index: 68}, {scope: {...scope, target: 'stderr'}},
    {scope: {...scope, recipient: 'pane'}}, {scope: {...scope, generation: 2}}]) {
    assert.deepEqual(planPalette(input, 67, {...original, ...other}).action,
      {kind: 'skip', cause: 'palette.original-mismatch'})
  }
  const saved = {...original, rgb: ['a', '02', '1234']}
  const {action} = planPalette(input, 67, saved)
  saved.rgb[0] = 'f'
  assert.deepEqual(action.original.rgb, ['a', '02', '1234'])
  assert.throws(() => planPalette(input, 256), TypeError)
  assert.throws(() => planPalette(input, 67, {...original, rgb: ['ff', 'ff', '?']}), TypeError)
})

test('set requires a grant and support for this recipient even with a known original', () => {
  const stale = {...grant, scope: {...scope, generation: 0}}
  const later = {...support('palette.set'), when: 'after', kind: 'effect', value: 'succeeded'}
  for (const [claims, cause] of [
    [[write[0], stale], 'palette.grant-required'],
    [[grant, later], 'support.missing'],
    [[...write, support('palette.set', false)], 'support.conflict'],
    [[...write, {...grant, value: 'deny'}], 'permission.denied']
  ]) {
    assert.deepEqual(planPalette(target(claims), 67, original).action, {kind: 'skip', cause})
  }
  const denied = planPalette(target([...write, ...pair, {...grant, operation: 'palette.pop', value: 'deny'}]), 67)
  assert.equal(denied.action.kind, 'skip')
  assert.equal(denied.pop.support, 'supported')
  assert.deepEqual(denied.pop.reasons[0], {rule: 'permission.denied', evidence: [4]})
})

test('rollback needs its own delivery path and an interactive recipient', () => {
  const both = [...write, ...pair]
  const blocked = target(both, {formatter: {'palette.pop': 'escape'}})
  const plan = planPalette(blocked, 67)
  assert.equal(plan.push.delivery.outcome, 'delivered')
  assert.equal(plan.pop.delivery.outcome, 'blocked')
  assert.equal(plan.action.kind, 'skip')
  assert.equal(planPalette(blocked, 67, original).action.kind, 'restore')
  for (const [options, cause] of [[{path: 'unknown'}, 'path.unknown'], [{role: 'machine'}, 'sink.machine'],
    [{output: {kind: 'file'}}, 'sink.noninteractive']]) {
    assert.deepEqual(planPalette(target(both, options), 67, original).action, {kind: 'skip', cause})
  }
})

import {createSession, parseReply, queryBytes, readPalette} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const q = {kind: 'palette', index: 67}
const answer = Buffer.from('\x1b]4;67;rgb:f/A0/0123\x07')
const preview = ['abab','cdcd','efef']
const trial = {scope, responder: 0, index: 67, baseline: original.rgb, requested: preview,
  changed: preview, popped: preview, preview, recovered: original.rgb}

test('OSC 4 has one bounded selector and preserves reported precision', () => {
  assert.deepEqual(parseReply(answer), {...q, rgb: ['f','A0','0123']})
  for (const index of [0,255]) assert.equal(Buffer.from(queryBytes({...q,index})).toString(),
    '\x1b]4;' + index + ';?\x1b\\')
  for (const index of [-1,256,1.1,NaN]) assert.throws(() => queryBytes({...q,index}))
  for (const bad of ['256;rgb:a/b/c','0;rgb:a/b','1;rgb:00000/b/c','0;rgb:a/b/c;1;rgb:a/b/c']) {
    assert.equal(parseReply(Buffer.from('\x1b]4;' + bad + '\x07')), undefined)
  }
})

test('palette permissions and path apply before dispatch, unknown support can be probed', async () => {
  for (const facts of [{observations: [{...grant, operation:'palette.query', value:'deny'}]},
    {path: 'unknown'}, {role:'machine'}, {output:{kind:'pipe'}}, {formatter:{'palette.query':'strip'}},
    {observations: [support('palette.query', false)]}]) {
    const h = fixture(true)
    const s = createSession({scope,output,...facts}, h.coordinator)
    assert.equal((await s.probe(q)).outcome.kind, 'skipped')
    assert.equal(h.writes.length, 0)
    h.clean()
  }
  const h = fixture(true)
  const s = createSession({scope,output}, h.coordinator)
  const p = s.probe(q, {responder:0})
  h.send(answer)
  s.invalidate({palette:67})
  assert.equal((await p).applied, false)
  h.clean()
})

test('only matched trials can establish a way back and negative evidence still wins', () => {
  const s = createSession({scope,output, observations:[grant]})
  s.declare({...q,rgb:original.rgb}, {responder:0})
  const before = s.snapshot()
  assert.equal(readPalette(before,67,trial).action.kind, 'restore')
  for (const change of [{scope:{...scope,generation:2}}, {index:68}, {responder:1}, {baseline:preview},
    {preview:original.rgb}, {changed:original.rgb}, {recovered:preview}]) {
    assert.equal(readPalette(before,67,{...trial,...change}).action.kind,'skip')
  }
  const bad = createSession({scope,output, observations:[grant, support('palette.set',false)]})
  bad.declare({...q,rgb:original.rgb}, {responder:0})
  assert.equal(readPalette(bad.snapshot(),67,trial).set.support, 'conflict')
  s.invalidate('theme')
  assert.equal(readPalette(s.snapshot(),67,trial).original,undefined)
  assert.equal(readPalette(s.snapshot(),67,{...trial,popped:original.rgb}).action.kind,'stack')
  assert.equal(readPalette(before,67).original.rgb[1],'3434')
})

test('a responding pane cannot provide the outer original', () => {
  const s = createSession({scope,output,path:{hops:[{kind:'layer',handles:{'palette.query':'native'}}],end:'display'}})
  s.declare({...q,rgb:original.rgb},{responder:0})
  s.declare({...q,rgb:original.rgb},1)
  assert.equal(readPalette(s.snapshot(),67).original,undefined)
  s.declare({...q,rgb:preview},{responder:1})
  assert.deepEqual(readPalette(s.snapshot(),67).original.rgb,preview)
})

test('equivalent intensities and a suspended owner cannot authorize a preview', () => {
  const s = createSession({scope,output,observations:[grant]})
  const equal = {...trial,baseline:['ab','cd','ef'],popped:preview,recovered:preview}
  assert.equal(readPalette(s.snapshot(),67,equal).action.kind,'skip')
  s.suspend()
  assert.equal(readPalette(s.snapshot(),67,{...trial,popped:original.rgb}).action.cause,'inactive')
})

test('declared pane readback never becomes a rollback for a forwarded write', async () => {
  const h = fixture(true)
  const handles = {'palette.query':'answered','palette.set':'native'}
  const path = {end:'display',hops:[{kind:'layer',handles}]}
  const s = createSession({scope,output,path,observations:write},h.coordinator)
  await assert.rejects(s.probe(q,{responder:1}),/Contradictory/)
  const p = s.probe(q)
  h.send(answer)
  const profile = readPalette((await p).snapshot,67,trial)
  assert.equal(profile.current.responder,0)
  assert.deepEqual(profile.current.reply.rgb,['f','A0','0123'])
  assert.equal(profile.original,undefined)
  assert.equal(profile.measured,undefined)
  assert.equal(profile.action.kind,'skip')
  h.clean()
})
