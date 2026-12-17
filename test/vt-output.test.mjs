import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, check, createSession, inspectEndpoint, planAttention, planAudience, snapshot, tracePath} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const facts = {platform: 'windows', direction: 'output', handle: 'private-device',
  display: 'private-display', process: 'private-process'}
const env = {TERM: 'xterm-256color', FORCE_COLOR: '3'}
const windows = (flags, extra) => inspectEndpoint({...facts, mode: {status: 'read', flags}, ...extra})

test('only two output bits on this writer can enable console VT processing', () => {
  for (const [flags, rule] of [[1, 'vt.disabled'], [3, 'vt.disabled'], [4, 'vt.unprocessed'],
    [5, 'vt.console'], [7, 'vt.console'], [512, 'vt.unprocessed'], [513, 'vt.disabled']]) {
    const host = windows(flags)
    const view = snapshot({output: host.output, env, links: 'always'})
    assert.deepEqual(view.vtOutput, capture(host).vtOutput)
    assert.equal(view.vtOutput.rule, rule)
    assert.equal(view.check('colour').action.kind, rule === 'vt.console' ? 'use' : 'fallback')
    assert.equal(view.check('hyperlink').action.kind, rule === 'vt.console' ? 'use' : 'fallback')
    assert.equal(view.check('hyperlink').support, 'unknown')
    assert.equal(view.check('text').action.kind, 'write')
    assert.doesNotMatch(JSON.stringify(view.explain('colour')), /private-/)
  }
  const input = windows(512, {direction: 'input'})
  assert.equal(input.vt, true)
  assert.throws(() => capture({output: {endpoint: input}}), TypeError)
  assert.throws(() => capture({output: {...windows(5).output, kind: 'pipe'}}), TypeError)
})

test('the mode belongs to the selected handle and cannot be recovered from an error code', () => {
  const mode = {status: 'failed', error: 6}
  const first = snapshot({...windows(0, {mode, transport: 'conpty'}), env})
  const pipe = snapshot({...windows(0, {mode, transport: 'pipe'}), env})
  assert.equal(first.vtOutput.status, 'unknown')
  assert.equal(pipe.vtOutput.status, 'disabled')
  assert.equal(first.check('colour').action.text, 'plain')
  assert.equal(pipe.check('colour').action.cause, 'vt.redirected')
  assert.equal(capture(windows(7, {transport: 'file'})).vtOutput.action, 'literal')
  mode.error = 7
  assert.equal(first.vtOutput.mode.error, 6)
  assert.equal(check('colour', {...windows(7), overlap: 'machine', env}).action.text, 'reroute')
})

test('no envelope or queued query bypasses a writer refusal', async () => {
  const input = capture({...windows(3), path: {hops: [{kind: 'layer', handles: {text: 'native'},
    forward: {kind: 'tmux', setting: 'on', visible: true, limit: 2048}}], end: 'display'}})
  assert.equal(tracePath(input, 'cursor.query').at, 'writer')
  for (const operation of ['colour', 'hyperlink', 'image', 'cursor.query']) {
    const plan = planAudience({operation, payload: Uint8Array.of(65), reply: 'none'},
      [{input, endpoint: 'supported', channel: 'paired'}], true)
    assert.ok(['text', 'decline'].includes(plan.action))
    assert.equal(plan.audience[0].reason, 'vt.disabled')
  }
  const host = fixture(true, true)
  const session = createSession(windows(7), host.coordinator)
  const old = session.snapshot()
  const pending = session.probe({kind: 'cursor'})
  session.attach(windows(3))
  host.release()
  assert.equal((await pending).applied, false)
  assert.equal((await session.probe({kind: 'version'})).outcome.reason, 'vt.disabled')
  assert.equal(old.vtOutput.action, 'controls')
  assert.deepEqual(host.writes, [])
  session.close()
  host.clean()
})

test('machine data stays query-free and a writer replacement cannot clear a possible late reply', async () => {
  const host = fixture(false)
  const session = createSession(windows(7), host.coordinator)
  const sent = session.probe({kind: 'cursor'})
  session.attach(windows(3))
  assert.equal((await sent).outcome.possibleLateReply, true)
  const skipped = await session.probe({kind: 'cursor'})
  assert.equal(skipped.outcome.possibleLateReply, true)
  for (const isolation of [{role: 'machine'}, {overlap: 'machine'}]) {
    const target = {...windows(7), ...isolation}
    session.attach(target)
    assert.equal((await session.probe({kind: 'attributes'})).outcome.kind, 'skipped')
    assert.equal(planAudience({operation: 'cursor.query', payload: Uint8Array.of(27), reply: 'required'},
      [{input: capture(target), endpoint: 'supported', channel: 'paired'}], true).action, 'decline')
  }
  assert.equal(host.writes.length, 1)
  session.close()
  host.clean()
})

test('unknown processing leaves barriers visible and incoming events independent', () => {
  const failed = capture({...windows(0, {mode: {status: 'failed', error: 6}}), formatter: {colour: 'strip'}})
  assert.equal(tracePath(failed, 'colour').outcome, 'blocked')
  assert.equal(capture({output: {...windows(7).output, isTTY: true}}).vtOutput.action, 'controls')
  for (const flags of [1, 3, 4, 5]) {
    const scope = {target: 'console', recipient: 'user', generation: 1}
    const common = {operation: 'notice.bell', scope, source: 'host', when: 'before'}
    const input = capture({...windows(flags), scope, observations: [{...common, kind: 'permission', value: 'allow'},
      {...common, kind: 'support', value: true}]})
    assert.equal(planAttention(input, {protocol: 'bell', recipients: 1}).action.kind, flags === 4 ? 'skip' : 'use')
    const replay = capture({scope, observations: input.observations, ...windows(flags, {destination: 'replay'})})
    assert.equal(planAttention(replay, {protocol: 'bell', recipients: 1}).action.kind, 'skip')
    for (const op of ['mouse.press', 'mouse.encoding.sgr', 'focus.event', 'notice.action']) {
      assert.equal(tracePath(input, op).outcome, 'delivered')
    }
    assert.equal(tracePath(input, 'mouse.mode.1000.enable').outcome, flags === 5 ? 'delivered' : 'blocked')
  }
})

test('replay carries requested styles but cannot answer or alter a saved responder', async () => {
  const host = fixture(false)
  const output = windows(0, {mode: {status: 'failed', error: 6}, transport: 'pipe', destination: 'replay'})
  assert.equal(snapshot({...output, env}).check('colour').action.encoding, 'rgb')
  const path = {hops: [{kind: 'layer', handles: {'cursor.query': 'answered'}}], end: 'display'}
  for (const writer of [output, windows(3), windows(7, {mode: undefined})]) {
    const session = createSession({...writer, path, formatter: {'cursor.query': 'strip'}}, host.coordinator)
    assert.equal((await session.probe({kind: 'cursor'})).outcome.kind, 'skipped')
    assert.throws(() => session.inject({kind: 'cursor', row: 1, column: 1}, {responder: 1}), /Contradictory/)
    session.close()
  }
  assert.deepEqual(host.writes, [])
  host.clean()
})

test('declared replay rejects every query family even on a processing console', () => {
  const input = capture(windows(7, {destination: 'replay'}))
  for (const operation of ['cursor.query', 'palette.query', 'clipboard.52.clipboard.read']) {
    assert.equal(tracePath(input, operation).writer, 'vt.replay')
    const plan = planAudience({operation, payload: Uint8Array.of(27), reply: 'none'},
      [{input, endpoint: 'supported', channel: 'paired'}], true)
    assert.equal(plan.action, 'decline')
  }
})

test('a replay sink has no interactive return path even with an enabled console underneath', () => {
  const scope = {target: 'writer', recipient: 'user', generation: 1}
  const common = {scope, source: 'host', when: 'before'}
  const evidence = {scope, observations: [
    {...common, kind: 'permission', operation: 'notice.99', value: 'allow'},
    ...['notice.99', 'notice.action'].map(operation => ({...common, operation, kind: 'support', value: true}))]}
  const request = {protocol: 99, recipients: 1, activate: true, returnPath: 'paired'}
  assert.equal(planAttention(capture({...windows(7), ...evidence}), request).action.kind, 'use')
  for (const writer of [windows(7, {destination: 'replay'}), inspectEndpoint({platform: 'posix',
    direction: 'output', handle: 'fd', transport: 'pipe', destination: 'replay'})]) {
    const view = {...writer, ...evidence, env: {TERM: 'xterm-256color'}}
    assert.equal(planAttention(capture(view), request).action.kind, 'skip')
    assert.equal(tracePath(capture(view), 'cursor.query').outcome, 'blocked')
    assert.equal(snapshot(view).check('colour').action.text, 'plain')
    assert.equal(snapshot({...view, env}).check('colour').action.encoding, 'rgb')
  }
})

test('redirected descriptors resolve the same way before and after endpoint inspection', () => {
  for (const kind of ['pipe', 'file']) {
    for (const destination of [undefined, 'replay']) {
      const endpoint = {...facts, mode: {status: 'failed', error: 6}, destination}
      const supplied = snapshot({output: {kind, endpoint}, env})
      const inspected = snapshot({...inspectEndpoint({...endpoint, transport: kind}), env})
      assert.equal(supplied.vtOutput.rule, destination ? 'vt.replay' : 'vt.redirected')
      assert.deepEqual(supplied.check('colour').action, inspected.check('colour').action)
    }
  }
})
