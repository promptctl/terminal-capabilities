import assert from 'node:assert/strict'
import test from 'node:test'
import {queryBytes} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const keyboard = {kind: 'keyboard'}
const flags = Buffer.from('\x1b[?0u')
const cursor = {kind: 'cursor'}
const image = {kind: 'image', id: 73}

for (const raw of [false, true]) {
  const adapter = raw ? 'bytes' : 'events'
  test(adapter + ' • claim before synchronous reply and preserve unrelated input', async () => {
    const h = fixture(raw)
    const key = Buffer.from('a')
    h.host.transmit = (_, report) => {
      h.send(key)
      h.send(flags)
      report('sent')
      h.send(flags)
    }
    const result = await h.coordinator.probe(keyboard)
    assert.deepEqual(result, {kind: 'reply', reply: {kind: 'keyboard', flags: 0}, origin: 'ordered',
      key: 'keyboard', possibleLateReply: false, timing: {sentAt: 0, receivedAt: 0}})
    assert.deepEqual(h.received(), Buffer.concat([key, flags]))
    h.clean()
  })

  test(adapter + ' • independent deadlines and one cancellation share one exchange', async () => {
    const h = fixture(raw)
    const controller = new AbortController()
    const one = h.coordinator.probe(keyboard, {timeoutMs: 10})
    const two = h.coordinator.probe(keyboard, {timeoutMs: 30, signal: controller.signal})
    const three = h.coordinator.probe(keyboard, {timeoutMs: 20})
    h.advance(10)
    controller.abort()
    h.send(flags)
    assert.deepEqual((await Promise.all([one, two, three])).map(r => r.kind), ['timeout', 'cancelled', 'reply'])
    assert.equal(h.writes.length, 1)
    h.clean()
  })

  test(adapter + ' • E35 replies resolve only their own exchange, including silence', async () => {
    for (const order of ['a', 'b', 'missing']) {
      const h = fixture(raw)
      const ack = h.coordinator.probe(image, {timeoutMs: 30})
      const position = h.coordinator.probe(cursor)
      const cpr = Buffer.from('\x1b[8;1R')
      const ok = Buffer.from('\x1b_Gi=73;OK\x1b\\')
      const events = order === 'a' ? [ok, cpr] : order === 'b' ? [cpr, ok] : [cpr]
      if (order !== 'missing') {
        const run = record('foundations/images/E35' + order + '.json').runs[order === 'a' ? 'direct' : 'tmux']
        assert.equal(Buffer.concat(events).toString('hex'), run.child.arms[0].replies)
      }
      for (const event of events) h.send(event)
      h.advance(30)
      assert.equal((await position).reply.row, 8)
      assert.equal((await ack).kind, order === 'missing' ? 'timeout' : 'reply')
      assert.deepEqual(h.coordinator.unresolved(), order === 'missing' ? ['image/73'] : [])
      h.clean()
    }
  })

  test(adapter + ' • F22/F24 readiness holds at planning and at actual write', async () => {
    for (const [field, value, reason] of [['paired', false, 'unpaired'], ['owned', false, 'not-owner'],
      ['paste', true, 'paste'], ['echo', true, 'echo'], ['frameOpen', true, 'open-frame'],
      ['buffered', 'unknown', 'buffered-input'], ['buffered', 'pending', 'buffered-input']]) {
      for (const early of [true, false]) {
        const h = fixture(raw, true)
        if (early) h.state[field] = value
        const result = h.coordinator.probe(keyboard)
        h.state[field] = value
        h.release()
        assert.deepEqual(await result, {kind: 'skipped', key: 'keyboard', reason, possibleLateReply: false})
        assert.equal(h.writes.length, 0)
        h.clean()
      }
    }
    const h = fixture(raw, true)
    const result = h.coordinator.probe(keyboard)
    h.send(flags)
    h.release()
    assert.equal((await result).reason, 'preexisting-reply')
    assert.deepEqual(h.received(), flags)
    assert.equal(h.writes.length, 0)
    h.clean()
  })

  test(adapter + ' • delivery risk survives failure, deadline, suspend, abort and closure', async () => {
    for (const stop of ['silence', 'partial', 'failed', 'throw', 'stuck', 'abort', 'suspend', 'close']) {
      const h = fixture(raw)
      const controller = new AbortController()
      h.host.transmit = (_, report) => {
        if (stop === 'throw') throw Error('after begin')
        if (stop !== 'stuck') report(['partial', 'failed'].includes(stop) ? stop : 'sent')
      }
      const result = h.coordinator.probe(keyboard, {signal: controller.signal})
      if (stop === 'abort') controller.abort()
      if (stop === 'suspend' || stop === 'close') h.coordinator[stop]()
      h.advance(200)
      const expected = {silence: 'timeout', stuck: 'timeout', abort: 'cancelled', suspend: 'suspended', close: 'closed'}
      assert.equal((await result).kind, expected[stop] ?? 'failed')
      assert.equal((await result).possibleLateReply, true)
      h.send(flags)
      assert.deepEqual(h.received(), flags)
      h.coordinator.resume()
      const next = await h.coordinator.probe(keyboard)
      assert.equal(stop === 'close' ? next.kind : next.reason, stop === 'close' ? 'closed' : 'unresolved-reply')
      assert.equal(h.writes.length, 1)
      h.clean()
    }
  })

  test(adapter + ' • late timer callback cannot renew a claim, cancellation before begin has no delivery', async () => {
    const h = fixture(raw, true)
    const controller = new AbortController()
    const cancelled = h.coordinator.probe(keyboard, {signal: controller.signal})
    controller.abort()
    h.release()
    assert.equal((await cancelled).possibleLateReply, false)
    assert.equal(h.writes.length, 0)
    const result = h.coordinator.probe(keyboard, {timeoutMs: 5})
    h.release()
    h.advance(5, false)
    h.send(flags)
    assert.equal((await result).kind, 'timeout')
    assert.deepEqual(h.received(), flags)
    h.clean()
  })

  test(adapter + ' • E31c late and stale schedules retain the unresolved successor risk', async () => {
    const runs = record('foundations/input/E31c.json').runs
    for (const name of ['direct-late', 'direct-stale', 'ssh-late', 'ssh-stale']) {
      const events = runs[name].child.events
      const bytes = label => Buffer.from(events.find(([, k]) => k === label)[2], 'hex')
      const h = fixture(raw)
      h.state.history = 'uncertain'
      const result = h.coordinator.probe(keyboard)
      if (name.endsWith('stale')) {
        h.send(bytes('preload'))
        assert.equal((await result).origin, 'uncertain')
        assert.equal(bytes('host-ctrl+a').toString('hex'), '1b5b39373b3575')
      } else {
        h.advance(200)
        assert.equal((await result).kind, 'timeout')
        assert.equal(bytes('host-ctrl+a').toString('hex'), '01')
      }
      assert.equal((await result).possibleLateReply, true)
      h.send(bytes('release'))
      h.send(bytes('ordinary'))
      assert.deepEqual(h.received(), bytes('read'))
      h.clean()
    }
  })
}

test('a later subscriber cannot revive an expired exchange before the timer runs', async () => {
  const h = fixture(true)
  const first = h.coordinator.probe(keyboard)
  h.advance(201, false)
  assert.equal((await h.coordinator.probe(keyboard)).reason, 'unresolved-reply')
  assert.equal((await first).kind, 'timeout')
  h.clean()
})

test('failed host cleanup remains visible without abandoning a second subscriber', async () => {
  const h = fixture(false)
  const claim = h.host.claim
  h.host.claim = offer => {
    const release = claim(offer)
    return () => { release(); throw Error('fixture cleanup failure') }
  }
  const results = [h.coordinator.probe(keyboard), h.coordinator.probe(keyboard)]
  h.send(flags)
  for (const result of await Promise.all(results)) {
    assert.equal(result.kind, 'reply')
    assert.equal(result.cleanupFailed, true)
  }
  h.clean()
})

test('a synchronous backlog offered during registration preempts the write, preserving the frame', async () => {
  const h = fixture(false)
  const attach = h.host.claim
  h.host.claim = offer => {
    const release = attach(offer)
    h.send(flags)
    return release
  }
  assert.equal((await h.coordinator.probe(keyboard)).reason, 'preexisting-reply')
  assert.deepEqual(h.received(), flags)
  assert.equal(h.writes.length, 0)
  h.clean()
})

test('a partial raw candidate is unresolved input until the host resolves the prefix', async () => {
  const h = fixture(true, true)
  const result = h.coordinator.probe(keyboard)
  h.input.feed(flags.subarray(0, 3))
  h.release()
  assert.equal((await result).reason, 'buffered-input')
  assert.equal(h.writes.length, 0)
  assert.deepEqual(h.received(), flags.subarray(0, 3))
  h.clean()
})

test('E06 • each query owns exactly one request without appending an extra DA1', () => {
  const cases = record('evidence/E06.json').cases[0].child.probes
  for (const [name, query] of [['xtversion', {kind: 'version'}], ['da1', {kind: 'attributes'}],
    ['decrqm_2004', {kind: 'mode', mode: 2004}], ['keyboard_flags', keyboard],
    ['background', {kind: 'colour', selector: 11}], ['cursor_position', cursor]]) {
    assert.equal(Buffer.from(queryBytes(query)).toString('hex'),
      cases.find(c => c.name === name).request_hex.replaceAll(' ', ''))
  }
  assert.equal(Buffer.from(queryBytes(image)).toString(), '\x1b_Gi=73,s=1,v=1,a=q,t=d,f=24;AAAA\x1b\\')
  assert.throws(() => queryBytes({kind: 'mode', mode: 0}))
})

test('registration and write errors preserve the phase without exposing raw host text', async () => {
  for (const [method, reason] of [['claim', 'claim.failed'], ['transmit', 'write.failed']]) {
    const h = fixture(false)
    h.host[method] = () => { throw Error('private session label') }
    const result = await h.coordinator.probe(keyboard)
    assert.equal(result.reason, reason)
    assert.equal(result.possibleLateReply, method === 'transmit')
    assert.ok(!JSON.stringify(result).includes('private session label'))
    h.clean()
  }
})

test('The default 200 ms boundary holds even before a delayed scheduler callback', async () => {
  for (const elapsed of [199, 200, 201]) {
    const h = fixture(true)
    const pending = h.coordinator.probe(keyboard)
    h.advance(elapsed, false)
    h.send(flags)
    const outcome = await pending
    assert.equal(outcome.kind, elapsed < 200 ? 'reply' : 'timeout')
    assert.equal(outcome.possibleLateReply, elapsed >= 200)
    assert.deepEqual(h.received(), elapsed < 200 ? Buffer.alloc(0) : flags)
    h.clean()
  }
})

test('The same DA1 and timeout require independent order and responder evidence', async () => {
  const {interpretKeyboard} = await import('terminal-capabilities')
  const h = fixture(true)
  const pending = h.coordinator.probe(keyboard)
  const marker = h.coordinator.probe({kind: 'attributes'})
  h.send(Buffer.from('\x1b[?1;2c'))
  h.advance(200)
  const proof = {result: await marker, responder: 'same', keyboardWrite: 'complete', pathOrder: 'keyboard-before-da1'}
  const outcome = await pending
  assert.equal(interpretKeyboard(outcome, proof).kind, 'absent-before-fence')
  for (const change of [{pathOrder: 'unknown'}, {pathOrder: 'reordered'}, {responder: 'unknown'}, {keyboardWrite: 'unknown'}]) {
    assert.equal(interpretKeyboard(outcome, {...proof, ...change}).kind, 'unknown')
  }
  h.clean()

  const owner = fixture(true)
  const flags = owner.coordinator.probe(keyboard)
  const barrier = owner.coordinator.probe({kind: 'attributes'})
  const paste = Buffer.from('x\x1b[200~\x1b[?0u\x1b[201~y')
  owner.send(Buffer.from('\x1b[?1;2c'))
  owner.send(paste)
  owner.advance(150)
  owner.send(Buffer.from('\x1b[?3u'))
  assert.deepEqual(interpretKeyboard(await flags, {...proof, pathOrder: 'reordered', result: await barrier}),
    {kind: 'flags', flags: 3, origin: 'ordered', timing: {sentAt: 0, receivedAt: 150}})
  assert.deepEqual(owner.received(), paste)
  owner.clean()
})
