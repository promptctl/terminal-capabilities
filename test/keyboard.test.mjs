import assert from 'node:assert/strict'
import test from 'node:test'
import {interpretKeyboard} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const keyboard = {kind: 'keyboard'}
const attributes = {kind: 'attributes'}
const flags = Buffer.from('\x1b[?0u')
const marker = Buffer.from('\x1b[?1;2c')

test('ordered keyboard replies retain zero as a received mask, without claiming key support', async () => {
  const h = fixture(true)
  h.host.transmit = (_query, report) => {
    h.send(flags)
    report('sent')
  }
  const result = await h.coordinator.probe(keyboard)
  assert.deepEqual(interpretKeyboard(result), {
    kind: 'flags', flags: 0, origin: 'ordered', timing: {sentAt: 0, receivedAt: 0}
  })
  assert.equal('keySupport' in interpretKeyboard(result), false)
  h.clean()
})

test('an untrusted arrival retains the mask but reports uncertain origin', async () => {
  const h = fixture(true)
  h.state.history = 'uncertain'
  h.host.transmit = (_query, report) => {
    h.send(flags)
    report('sent')
  }
  const result = await h.coordinator.probe(keyboard)
  assert.deepEqual(interpretKeyboard(result), {
    kind: 'uncertain-origin', flags: 0, origin: 'uncertain', timing: {sentAt: 0, receivedAt: 0}
  })
  h.clean()
})

test('only a committed keyboard request and ordered same-responder DA1 fence establish absence', async () => {
  const h = fixture(true)
  h.host.transmit = (query, report) => {
    if (query.kind === 'attributes') h.send(marker)
    report('sent')
  }
  const pendingFlags = h.coordinator.probe(keyboard)
  const pendingFence = h.coordinator.probe(attributes)
  h.advance(200)
  const [flagsResult, fenceResult] = await Promise.all([pendingFlags, pendingFence])
  assert.equal(flagsResult.kind, 'timeout')
  assert.equal(flagsResult.possibleLateReply, true)
  assert.equal(fenceResult.kind, 'reply')
  assert.deepEqual(h.writes.map(query => query.kind), ['keyboard', 'attributes'])
  assert.deepEqual(interpretKeyboard(flagsResult, {
    result: fenceResult, keyboardWrite: 'complete', pathOrder: 'keyboard-before-da1', responder: 'same'
  }), {kind: 'absent-before-fence', keyboard: flagsResult, fence: fenceResult})
  for (const evidence of [
    {result: fenceResult, keyboardWrite: 'complete', pathOrder: 'keyboard-before-da1', responder: 'unknown'},
    {result: fenceResult, keyboardWrite: 'complete', pathOrder: 'reordered', responder: 'same'},
    {result: fenceResult, keyboardWrite: 'complete', pathOrder: 'unknown', responder: 'same'},
    {result: fenceResult, keyboardWrite: 'unknown', pathOrder: 'keyboard-before-da1', responder: 'same'}
  ]) {
    assert.equal(interpretKeyboard(flagsResult, evidence).kind, 'unknown')
  }
  h.clean()
})

test('a partial keyboard write cannot become absence even when a separate DA1 is returned', async () => {
  const h = fixture(false)
  h.host.transmit = (query, report) => {
    if (query.kind === 'keyboard') report('partial')
    else {
      h.send(marker)
      report('sent')
    }
  }
  const failed = await h.coordinator.probe(keyboard)
  const fence = await h.coordinator.probe(attributes)
  assert.equal(failed.kind, 'failed')
  assert.equal(fence.kind, 'reply')
  assert.equal(interpretKeyboard(failed, {
    result: fence, keyboardWrite: 'complete', pathOrder: 'keyboard-before-da1', responder: 'same'
  }).kind, 'unknown')
  h.clean()
})

test('echo and paste prevent dispatch and leave reply-shaped bytes with the input owner', async () => {
  for (const [state, input] of [
    [{echo: true}, flags],
    [{paste: true}, Buffer.from('\x1b[200~A\x1b[?0uB\x1b[201~')]
  ]) {
    const h = fixture(false)
    Object.assign(h.state, state)
    const result = await h.coordinator.probe(keyboard)
    assert.equal(result.kind, 'skipped')
    assert.equal(interpretKeyboard(result).kind, 'unknown')
    assert.equal(h.writes.length, 0)
    h.send(input)
    assert.deepEqual(h.received(), input)
    h.clean()
  }
})

test('E18/E19 • a matching mask, the applied mode, and PTY echo are independent facts', () => {
  const e18 = record('evidence/E18.json').child.cases
  const prompt = e18.prompt
  const held = e18.held
  const value = events => events.find(([, name]) => name === 'response')?.[2]
  const active = events => events.find(([, name]) => name === 'active')?.[2]
  assert.equal(value(prompt.events), '1b5b3f3075')
  assert.equal(value(held.events), '1b5b3f3075')
  assert.equal(active(prompt.events), '1b5b3f3175')
  assert.equal(active(held.events), '1b5b3f3075')
  assert.deepEqual(prompt.app.keys, held.app.keys)

  const e19 = record('evidence/E19.json').child.cases
  assert.deepEqual(e19.echo.events.find(([, name]) => name === 'response')[2],
    e19.quiet.events.find(([, name]) => name === 'response')[2])
  assert.notEqual(e19.echo.lflags[1] & e19.echo.echo_mask, 0)
  assert.equal(e19.quiet.lflags[1] & e19.quiet.echo_mask, 0)
  assert.ok(e19.echo.events.some(([, name, bytes]) => name === 'output' && bytes === '5e5b5b3f3075'))
  assert.ok(!e19.quiet.events.some(([, name, bytes]) => name === 'output' && bytes === '5e5b5b3f3075'))
  assert.deepEqual(e19.echo.app.keys, e19.quiet.app.keys)
})

test('E31c/F36 • the same genuine zero mask coexists with different Ctrl+A encodings and successor input', () => {
  const runs = record('foundations/input/E31c.json').runs
  const late = runs['direct-late'].child.events
  const stale = runs['direct-stale'].child.events
  const event = (events, name) => events.find(([, kind]) => kind === name)?.[2]
  for (const events of [late, stale]) assert.equal(event(events, 'answer'), '1b5b3f3075')
  assert.equal(event(late, 'active'), '1b5b3f3075')
  assert.equal(event(stale, 'active'), '1b5b3f3175')
  assert.equal(event(late, 'host-ctrl+a'), '01')
  assert.equal(event(stale, 'host-ctrl+a'), '1b5b39373b3575')
  assert.equal(event(late, 'read'), '1b5b3f30754e4558540a')
  assert.equal(event(stale, 'read'), '1b5b3f30754e4558540a')
})
