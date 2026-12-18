import test from 'node:test'
import assert from 'node:assert/strict'
import {createSession, readTheme} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const bg = {kind: 'colour', selector: 11}
const pane = {responder: 0}, outer = {responder: 1}
const dark = Buffer.from('\x1b]11;rgb:0/0/0\x07')
const target = {output: {kind: 'tty'}, path: {hops: [{kind: 'unknown'}], end: 'display'}}
const white = {...bg, rgb: ['f','ff','Fff']}

test('The initial view is independent of both response order and later changes', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  session.declare(white, pane)
  const first = session.snapshot()
  assert.equal(readTheme(first, outer).variant, 'neutral')
  assert.equal(readTheme(first, pane).variant, 'light')
  assert.equal((await session.refineTheme(pane)).kind, 'current')
  for (const facts of [{transparent: true}, {transparent: 'unknown'}, {reverse: 'unknown'}]) {
    const surface = {...pane, ...facts}
    assert.equal(readTheme(first, surface).reason, 'unresolved-background')
    assert.equal((await session.refineTheme(surface)).kind, 'unavailable')
  }
  assert.deepEqual(h.writes, [])
  h.host.transmit = (_, report) => { report('sent'); h.send(dark) }
  const firstProbe = session.refineTheme(outer)
  const second = session.refineTheme(outer)
  assert.ok((await firstProbe).applied)
  assert.equal((await second).kind, 'pending')
  assert.deepEqual(h.writes, [bg])
  const next = session.snapshot()
  assert.equal(readTheme(next, outer).variant, 'dark')
  assert.equal(readTheme(first, outer).variant, 'neutral')
  session.invalidate({theme: 0})
  assert.equal(readTheme(session.snapshot(), pane).reason, 'missing')
  assert.equal(readTheme(session.snapshot(), outer).variant, 'dark')
  h.clean()
})

test('The host owns the synchronized frame and cancellation', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  h.state.frameOpen = true
  assert.equal((await session.refineTheme(pane)).outcome.reason, 'open-frame')
  h.state.frameOpen = false
  const controller = new AbortController()
  const inverted = {...pane, reverse: true}
  const pending = session.refineTheme(inverted, {signal: controller.signal})
  assert.deepEqual(h.writes,[{kind:'colour',selector:10}])
  controller.abort()
  assert.equal((await pending).outcome.kind, 'cancelled')
  assert.equal(readTheme(session.snapshot(), inverted).variant, 'neutral')
  h.clean()
})

for (const change of ['theme','suspend','attach']) {
  test(change+' retires accepted colours before the session continuation', async () => {
    const h = fixture(true)
    const session = createSession(target, h.coordinator)
    const work = session.refineTheme(outer)
    h.send(dark)
    if (change === 'theme') session.invalidate({theme:1})
    if (change === 'suspend') { session.suspend(); session.resume() }
    if (change === 'attach') session.attach(target)
    assert.equal((await work).applied, false)
    assert.equal(readTheme(session.snapshot(), outer).variant, 'neutral')
    h.clean()
  })
}

test('A class-based renderer can cancel or disable a theme probe before writing', async () => {
  const h = fixture(true)
  const session = createSession(target,h.coordinator)
  class Cell {
    get responder() { return 1 }
    get reverse() { return true }
  }
  class Budget { get timeoutMs() { return 0 } }
  class Cancelled { get signal() { return AbortSignal.abort() } }
  const cell = new Cell()
  assert.equal(readTheme(session.snapshot(), cell).query.selector, 10)
  assert.equal((await session.refineTheme(cell, new Budget())).outcome.kind, 'timeout')
  assert.equal((await session.refineTheme(cell, new Cancelled())).outcome.kind, 'cancelled')
  assert.deepEqual(h.writes, [])
  h.clean()
})
