import test from 'node:test'
import assert from 'node:assert/strict'
import {createSession, snapshot, parseReply} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const scope = {target: 'tty', generation: 1, recipient: 'A'}
const pane = {kind: 'layer', handles: {hyperlink: 'native'}}
const target = {scope, output: {kind: 'tty'}, path: {hops: [pane, {kind: 'unknown'}], end: 'display'}}
const version = {kind: 'version'}, mode = {kind: 'mode', mode: 2004}
const keyboard = {kind: 'keyboard'}, attributes = {kind: 'attributes'}, cursor = {kind: 'cursor'}
const responses = record('evidence/E06.json').cases.find(row => row.case === 'tmux-inside-screen').child.probes
const frame = name => Buffer.from(responses.find(r => r.name === name).reply_hex.replaceAll(' ', ''), 'hex')
const next = {...target, scope: {...scope, generation: 2, recipient: 'B'}}

test('nested renderer • the first paint needs no round trip and a pane answer refines only hop zero', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const first = session.snapshot()
  assert.deepEqual(h.writes, [])
  assert.equal(first.check('hyperlink').action.text, 'plain-url')
  assert.equal(first.read(mode), undefined)
  const requests = [session.probe(version), session.probe(mode)]
  h.send(frame('xtversion'))
  h.send(frame('decrqm_2004'))
  const results = await Promise.all(requests)
  assert.ok(results.every(r => r.applied))
  const updated = session.snapshot()
  assert.equal(updated.read(version).reply.identity, 'tmux 3.8a')
  assert.deepEqual(updated.read(mode), {reply: {...mode, status: 'reset'}, generation: 1, source: 'probe', at: 0,
    timing: {sentAt: 0, receivedAt: 0}})
  assert.equal(updated.read(mode, 2), undefined)
  assert.equal(first.read(version), undefined)
  assert.deepEqual(updated.explain('hyperlink'), snapshot(target).explain('hyperlink'))
  assert.equal(updated.explain('hyperlink').delivery.at, 1)
  session.close()
  h.clean()
})

test('declared and injected replies work with no connection and snapshot their values', async () => {
  const session = createSession(target)
  const codes = [1, 2]
  session.declare({...attributes, codes})
  session.inject(parseReply(frame('decrqm_2004')), 2)
  codes.push(9)
  assert.deepEqual(session.snapshot().read(attributes).reply.codes, [1, 2])
  assert.equal(session.snapshot().read(mode, 2).source, 'injected')
  assert.equal(session.snapshot().read(mode), undefined)
  assert.equal((await session.probe(mode)).outcome.reason, 'no-owner')
  assert.throws(() => session.inject(parseReply(frame('xtversion')), 3))
})

test('selective expiry and suspension preserve old views without reviving their readings', () => {
  const session = createSession(target)
  const colour = {kind: 'colour', selector: 11}
  const other = {kind: 'mode', mode: 2026}
  for (const reply of [{...cursor, row: 1, column: 2}, {...colour, rgb: ['1','2','3']},
    {...other, status: 'set'}, {...mode, status: 'reset'}]) session.inject(reply)
  const first = session.snapshot()
  session.invalidate('resize')
  assert.equal(session.snapshot().read(cursor), undefined)
  assert.ok(session.snapshot().read(colour))
  session.invalidate('theme')
  assert.equal(session.snapshot().read(colour), undefined)
  session.invalidate({mode: 2004})
  assert.equal(session.snapshot().read(mode), undefined)
  assert.equal(session.snapshot().read(other).reply.status, 'set')
  session.suspend()
  session.resume()
  assert.equal(session.snapshot().read(other), undefined)
  assert.equal(first.read(cursor).reply.column, 2)
})

test('a completed reply cannot cross a continuation boundary after reattachment or mode transition', async () => {
  for (const change of ['attach', 'mode']) {
    const h = fixture(false)
    const session = createSession(target, h.coordinator)
    const pending = session.probe(mode)
    h.send(frame('decrqm_2004'))
    if (change === 'attach') session.attach(next)
    else session.invalidate({mode: 2004})
    const result = await pending
    assert.equal(result.outcome.kind, 'reply')
    assert.equal(result.applied, false)
    assert.equal(result.snapshot.read(mode), undefined)
    h.clean()
  }
})

test('one renderer retiring cannot take another subscriber’s claim', async () => {
  const h = fixture(false)
  const a = createSession(target, h.coordinator), b = createSession(target, h.coordinator)
  const first = a.probe(mode), second = b.probe(mode)
  a.close()
  h.send(frame('decrqm_2004'))
  assert.equal((await first).outcome.kind, 'retired')
  assert.equal((await second).applied, true)
  assert.equal(h.writes.length, 1)
  h.clean()
})

test('E11, E14 and E162c • a late reply with keys cannot cross the unchanged client grid', async () => {
  const paths = record('evidence/E11.json').paths
  const schedules = Object.values(paths).map(p => p.trials.held.findLast(e => e[1] === 'read')[2])
  const events = record('evidence/E14.json').events
  schedules.push(...events.filter(e => ['held', 'queued'].includes(e.label)).map(e => e.hex))
  const held = record('evidence/E162c.json').cases.filter(row => row.arm === 'held')
  assert.deepEqual(new Set(held.map(row => row.path)), new Set(['direct', 'ssh-guest']))
  schedules.push(...held.map(row => row.application.successor.map(chunk => chunk.hex).join('')))
  assert.ok(events.filter(e => e.kind === 'membership').every(e => e.pane_grid.join() === '80,24'))
  for (const hex of schedules) {
    const h = fixture(true)
    const session = createSession(target, h.coordinator)
    const outstanding = session.probe(cursor)
    session.detach()
    assert.equal((await outstanding).outcome.possibleLateReply, true)
    assert.equal(session.snapshot().status, 'detached')
    assert.throws(() => session.attach(target))
    session.attach(next)
    assert.equal((await session.probe(cursor)).outcome.reason, 'unresolved-reply')
    h.send(Buffer.from(hex, 'hex'))
    assert.equal(h.received().toString('hex'), hex)
    assert.equal(session.snapshot().read(cursor), undefined)
    h.coordinator.boundary()
    const fresh = session.probe(cursor)
    h.send(frame('cursor_position'))
    assert.equal((await fresh).snapshot.read(cursor).generation, 2)
    h.clean()
  }
})

test('E31c • origin uncertainty survives local success, echo restoration and a new renderer', async () => {
  const events = record('foundations/input/E31c.json').runs['direct-stale'].child.events
  const bytes = name => Buffer.from(events.find(([, k]) => k === name)[2], 'hex')
  const h = fixture(true)
  h.state.history = 'uncertain'
  const initial = createSession(target, h.coordinator)
  const flags = initial.probe(keyboard), device = initial.probe(attributes)
  h.send(bytes('preload'))
  assert.equal((await flags).outcome.origin, 'uncertain')
  assert.equal(initial.snapshot().read(keyboard), undefined)
  h.advance(200)
  assert.equal((await device).outcome.kind, 'timeout')
  initial.close()
  h.state.echo = true
  const successor = createSession(next, h.coordinator)
  for (const query of [keyboard, attributes]) {
    assert.equal((await successor.probe(query)).outcome.reason, 'unresolved-reply')
  }
  h.send(bytes('release'))
  h.send(bytes('ordinary'))
  assert.deepEqual(h.received(), bytes('read'))
  assert.ok(events.find(([, k, data]) => k === 'writer' && data === '5e5b5b3f30754e4558540d0a'))
  const fresh = fixture(false)
  const request = createSession(next, fresh.coordinator).probe(keyboard)
  fresh.send(bytes('release'))
  assert.equal((await request).applied, true)
  h.clean()
  fresh.clean()
})

test('a surviving shared exchange cannot acquire a new client or invalidated observer', async () => {
  const h = fixture(false)
  const a = createSession(target, h.coordinator), b = createSession(target, h.coordinator)
  const first = a.probe(mode), second = b.probe(mode)
  const c = createSession(next, h.coordinator)
  assert.equal((await c.probe(mode)).outcome.reason, 'prior-subject')
  a.invalidate({mode: 2004})
  assert.equal((await first).outcome.kind, 'retired')
  assert.equal((await a.probe(mode)).outcome.reason, 'prior-subject')
  a.attach(next)
  assert.equal((await a.probe(mode)).outcome.reason, 'prior-subject')
  h.send(frame('decrqm_2004'))
  assert.equal((await second).applied, true)
  assert.equal(a.snapshot().read(mode), undefined)
  h.clean()
})

test('an invalid declaration cannot overwrite a valid reading or cancel the live probe', async () => {
  const h = fixture(false), session = createSession(target, h.coordinator)
  session.inject({...mode, status: 'set'})
  const request = session.probe(mode)
  for (const bad of [{...mode, status: 'invalid'}, {...cursor, row: 0, column: 1},
    {...keyboard, flags: -1}, {...attributes, codes: [null]}, {...version, identity: {}},
    {kind: 'image', id: 3, code: 'OK', result: 'error'}, {kind: 'colour', selector: 10, rgb: ['0']}]) {
    assert.throws(() => session.declare(bad), TypeError)
  }
  assert.equal(session.snapshot().read(mode).reply.status, 'set')
  h.send(frame('decrqm_2004'))
  assert.equal((await request).applied, true)
  h.clean()
})

test('host cleanup can synchronously replace the attachment while an observation retires a claim', async () => {
  const h = fixture(false), session = createSession(target, h.coordinator)
  const claim = h.host.claim
  h.host.claim = offer => {
    const release = claim(offer)
    return () => { release(); session.attach(next) }
  }
  const request = session.probe(mode)
  session.declare({...mode, status: 'set'})
  assert.equal((await request).outcome.kind, 'retired')
  assert.equal(session.snapshot().generation, 2)
  assert.equal(session.snapshot().read(mode), undefined)
  h.clean()
})

test('a client switch inside preflight cannot emit a request for the retired renderer', async () => {
  const h = fixture(false), session = createSession(target, h.coordinator)
  const inspect = h.host.inspect
  h.host.inspect = () => { session.attach(next); return inspect() }
  assert.equal((await session.probe(mode)).outcome.kind, 'retired')
  assert.deepEqual(h.writes, [])
  h.clean()
})

test('unscoped renderers cannot assert a common client by generation number alone', async () => {
  const h = fixture(false)
  const a = createSession({output: {kind: 'tty'}}, h.coordinator)
  const b = createSession({output: {kind: 'tty'}}, h.coordinator)
  const active = a.probe(mode)
  assert.equal((await b.probe(mode)).outcome.reason, 'prior-subject')
  h.send(frame('decrqm_2004'))
  assert.ok((await active).applied)
  assert.equal(b.snapshot().read(mode), undefined)
  h.clean()
})

test('Different named responders cannot join an otherwise identical exchange', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const sample = {kind: 'colour', selector: 11}
  // [LAW:single-enforcer] A shared application scope is insufficient for two different grids.
  const one = session.probe(sample, {responder: 1})
  const two = await session.probe(sample, {responder: 2})
  assert.equal(two.outcome.reason, 'prior-subject')
  h.send(Buffer.from('\x1b]11;rgb:1/2/3\x07'))
  const {snapshot} = await one
  assert.equal(snapshot.read(sample, 1).responder, 1)
  assert.equal(snapshot.read(sample, 2), undefined)
  assert.equal(h.writes.length, 1)
  h.clean()
})
