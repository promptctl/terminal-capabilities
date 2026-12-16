import test from 'node:test'
import assert from 'node:assert/strict'
import {catalogue, createSession, parseReply} from 'terminal-capabilities'
import {record} from './records.mjs'
import {fixture} from './probe-host.mjs'

const version = {kind: 'version'}
const target = {output: {kind: 'tty'}}
const positive = {...version, identity: 'alacritty 0.11.0 (8dbaa0b)'}
const hinted = {...target, env: {TERM_PROGRAM: 'alacritty', TERM_PROGRAM_VERSION: '0.11.0'}}
const direct = {responder: 0}
const link = 'hyperlink'
const frame = release => Buffer.from(record('foundations/linux/evidence/ubuntu-' + release + '/E23.json')
  .runs.find(r => r.case === 'gnome-terminal-direct').probe.queries.terminal_version.response_hex, 'hex')

test('ordered XTVERSION refines the display alone and retires with the attachment', async () => {
  for (const [release, engine] of [['24.04', '0.76.0'], ['26.04', '0.84.0']]) {
    const h = fixture(true)
    const session = createSession(target, h.coordinator)
    const first = session.snapshot()
    const pending = session.probe(version, direct)
    h.send(frame(release))
    const {snapshot: next, applied} = await pending
    assert.equal(applied, true)
    const trace = next.explain(link)
    assert.equal(trace.parser.version, engine)
    assert.equal(trace.parser.source, 'probe')
    assert.equal(trace.parser.at, 0)
    assert.equal(trace.advice.action.text, 'include-url')
    assert.equal(first.check(link).support, 'unknown')
    session.attach(target)
    assert.equal(session.snapshot().check(link).support, 'unknown')
    assert.equal(next.check(link).support, 'supported')
    session.close()
  }
})

test('a writer slot, a pane and an uncertain endpoint leave passive evidence alone', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const first = session.snapshot().explain(link)
  const pending = session.probe(version)
  const bytes = frame('24.04')
  h.send(bytes)
  assert.deepEqual((await pending).snapshot.explain(link), first)
  const reply = parseReply(bytes)
  session.inject(reply, 0)
  assert.deepEqual(session.snapshot().explain(link), first)
  for (const end of ['display', 'unknown']) {
    session.attach({...target, path: {hops: [{kind: 'unknown'}], end}})
    session.inject(reply, direct)
    assert.equal(session.snapshot().check(link).support, 'unknown')
    session.inject(reply, {responder: 1})
    const {support, action} = session.snapshot().check(link)
    assert.equal(support, end === 'display' ? 'supported' : 'unknown')
    assert.equal(action.text, 'plain-url')
  }
})

test('bad identities displace inherited guesses and stay private, executable forms need a host', () => {
  const session = createSession(hinted)
  assert.equal(session.snapshot().check(link).support, 'supported')
  for (const identity of ['alacritty 0.11.0 (8dbaa0c)', 'VTE(7600)private', 'VTE(07600)', 'VTE(7601)']) {
    session.declare({...version, identity}, direct)
    const report = session.snapshot().explain(link)
    assert.equal(report.advice.support, 'unknown')
    assert.ok(!JSON.stringify(report).includes(identity))
  }
  session.inject(positive, direct)
  assert.equal(session.snapshot().check(link).support, 'unknown')
  session.attach({...hinted, build: {product: 'alacritty', variant: 'fork', version: '0.11.0'}})
  session.declare(positive, direct)
  assert.equal(session.snapshot().check(link).support, 'unknown')
})

test('a corrected denial exposes the initial parser evidence without reacquiring the host', () => {
  const scope = {target: 'w', recipient: 'd', generation: 1}
  const denial = {scope, source: 'host', operation: link, kind: 'support', value: false, when: 'before'}
  let reads = 0
  const session = createSession({scope, output: {get isTTY() { reads++; return true }}, observations: [denial]})
  session.declare(positive, direct)
  const before = session.snapshot()
  assert.equal(before.explain(link).parser.disposition, 'superseded')
  const fixed = before.correctFor(link, 0, {...denial, value: true}).explain(link)
  assert.equal(fixed.original, before.check(link))
  assert.equal(fixed.parser.disposition, 'corroborated')
  assert.equal(reads, 1)
})

test('a withdrawn rule stays withdrawn across suspend, resume and reattachment', () => {
  const session = createSession(hinted, undefined, catalogue(undefined, ['F07']))
  session.declare(positive, direct)
  for (const change of [session.suspend, session.resume, () => session.attach(hinted)]) {
    assert.equal(session.snapshot().check(link).support, 'unknown')
    change()
    assert.equal(session.snapshot().read(version), undefined)
  }
  assert.equal(session.snapshot().check(link).support, 'unknown')
})

test('an unbound reading cannot cancel or displace an identified display', async () => {
  const h = fixture(true)
  const session = createSession(hinted, h.coordinator)
  session.declare({...version, identity: 'alacritty 0.10.1 (2844606)'}, direct)
  const pending = session.probe(version, direct)
  session.inject({...version, identity: 'tmux 3.8a'})
  assert.equal(session.snapshot().check(link).support, 'unsupported')
  assert.equal(session.snapshot().read(version).responder, 0)
  assert.equal(session.snapshot().readUnbound(version).reply.identity, 'tmux 3.8a')
  h.send(frame('24.04'))
  assert.equal((await pending).applied, true)
  assert.equal(session.snapshot().check(link).support, 'supported')
})

test('a replacement during attribution cannot inherit the previous display identity', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const position = {get responder() { session.attach(target); return 0 }}
  assert.throws(() => session.declare(positive, position), /Session changed/)
  await assert.rejects(session.probe(version, position), /Session changed/)
  assert.equal(session.snapshot().check(link).support, 'unknown')
  assert.deepEqual(h.writes, [])
})

test('disabled VTE policy blocks encoding even with a parser and explicit preference', () => {
  const scope = {target: 'w', recipient: 'd', generation: 1}
  const session = createSession({...target, scope, links: 'always', observations: [
    {operation: link, scope, source: 'widget', when: 'before', kind: 'state', value: 'disabled'}
  ]})
  session.inject(parseReply(frame('24.04')), direct)
  const advice = session.snapshot().check(link)
  assert.equal(advice.support, 'supported')
  assert.equal(advice.action.text, 'plain-url')
  assert.equal(advice.action.cause, 'operation.disabled')
})

test('a newer answer wins when cleanup completes another exchange within the same clock tick', async () => {
  const h = fixture(false)
  const session = createSession(target, h.coordinator)
  const claim = h.host.claim
  let newer
  h.host.claim = offer => {
    const release = claim(offer)
    h.host.claim = claim
    return () => {
      release()
      newer = session.probe(version, direct)
      h.send(frame('26.04'))
    }
  }
  const older = session.probe(version, direct)
  h.send(frame('24.04'))
  assert.equal((await older).applied, false)
  assert.equal((await newer).applied, true)
  assert.equal(session.snapshot().explain(link).parser.version, '0.84.0')
  h.clean()
})

test('a saved responder respects known query termination', () => {
  const layer = {kind: 'layer', handles: {'cursor.query': 'answered'}}
  const session = createSession({...target, path: {hops: [layer], end: 'display'}})
  assert.throws(() => session.inject({kind: 'cursor', row: 2, column: 1}, {responder: 1}), /Contradictory/)
})

test('preflight cannot steal a pane exchange or send after the input owner closes', async () => {
  const h = fixture(false)
  const session = createSession({...target, path: {hops: [{kind: 'unknown'}], end: 'display'}}, h.coordinator)
  const inspect = h.host.inspect
  let inner
  h.host.inspect = () => {
    h.host.inspect = inspect
    inner = session.probe(version, direct)
    return inspect()
  }
  const display = session.probe(version, {responder: 1})
  h.send(frame('24.04'))
  assert.equal((await display).outcome.reason, 'prior-subject')
  assert.equal((await inner).snapshot.check(link).support, 'unknown')
  h.host.inspect = () => { h.coordinator.close(); return inspect() }
  assert.equal((await session.probe(version, direct)).outcome.kind, 'closed')
  assert.equal(h.writes.length, 1)
  h.clean()
})

test('a nested probe can complete before its caller reserves a wire exchange', async () => {
  const h = fixture(false)
  const session = createSession(target, h.coordinator)
  let inner
  const outer = session.probe(version, {responder: 0, get timeoutMs() {
    inner = session.probe(version, direct)
    h.send(frame('24.04'))
    return 200
  }})
  h.send(frame('26.04'))
  await inner
  assert.equal((await outer).applied, true)
  assert.equal(session.snapshot().explain(link).parser.version, '0.84.0')
  h.clean()
})

test('retirement during the last host property read prevents committing a stale probe', async () => {
  const h = fixture(false)
  const session = createSession(target, h.coordinator)
  const inspect = h.host.inspect
  let count = 0
  h.host.inspect = () => ++count === 2
    ? {...inspect(), get history() { session.attach(target); return 'ordered' }}
    : inspect()
  const {outcome} = await session.probe(version, direct)
  assert.equal(outcome.kind, 'retired')
  assert.deepEqual(h.writes, [])
  h.clean()
})

test('a write expiring during inspection leaves no late response for the next display', async () => {
  const h = fixture(false)
  const session = createSession(target, h.coordinator)
  const inspect = h.host.inspect
  let calls = 0
  h.host.inspect = () => {
    if (++calls === 2) h.advance(5, false)
    return inspect()
  }
  const {outcome} = await session.probe(version, {...direct, timeoutMs: 5})
  assert.equal(outcome.kind, 'timeout')
  assert.deepEqual(h.writes, [])
  assert.deepEqual(h.coordinator.unresolved(), [])
  h.clean()
})

test('cancelling the first subscription still lets a surviving subscriber start', async () => {
  const h = fixture(false)
  const session = createSession(target, h.coordinator)
  let other, removed = false
  const signal = {aborted: false, addEventListener(_type, abort) {
    other = session.probe(version, direct)
    abort()
  }, removeEventListener() { removed = true }}
  const first = session.probe(version, {...direct, signal})
  h.send(frame('24.04'))
  assert.equal((await first).outcome.kind, 'cancelled')
  assert.equal((await other).applied, true)
  assert.equal(removed, true)
  h.clean()
})

test('an expired subscriber can restore echo before its peer commits the query', async () => {
  const h = fixture(false, true)
  const session = createSession(target, h.coordinator)
  const schedule = h.host.schedule
  h.host.schedule = (deadline, expire) => {
    const stop = schedule(deadline, expire)
    return () => { stop(); if (deadline === 5) h.state.echo = true }
  }
  const first = session.probe(version, {...direct, timeoutMs: 5})
  const second = session.probe(version, {...direct, timeoutMs: 10})
  h.advance(5, false)
  h.release()
  assert.equal((await first).outcome.kind, 'timeout')
  assert.equal((await second).outcome.reason, 'echo')
  assert.deepEqual(h.writes, [])
  h.clean()
})
