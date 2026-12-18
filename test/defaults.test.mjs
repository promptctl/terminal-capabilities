import test from 'node:test'
import assert from 'node:assert/strict'
import {createSession, readDefaults} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const bg = {kind: 'colour', selector: 11}
const output = {kind: 'tty'}
const pane = {output, path: {hops: [{kind: 'unknown'}], end: 'display'}}

test('A writer observation cannot satisfy, cancel or replace an attributed colour request', async () => {
  const h = fixture(true)
  const session = createSession(pane, h.coordinator)
  const pending = session.probe(bg, {responder: 0})
  const unbound = {...bg, rgb: ['A','bC','123']}
  session.inject(unbound)
  assert.equal(readDefaults(session.snapshot()).background.reason, 'unattributed')
  h.advance(7)
  h.send(Buffer.from(record('evidence/E111.json').rows[2].child[11].reply, 'hex'))
  const {snapshot: view, applied} = await pending
  assert.ok(applied)
  assert.deepEqual(view.readUnbound(bg).reply, unbound)
  assert.deepEqual(readDefaults(view).background, {status: 'reported', source: 'probe',
    rgb: ['1212','3434','5656'], bits: [16,16,16], timing: {sentAt: 0, receivedAt: 7}})
  session.inject(unbound)
  assert.equal(readDefaults(session.snapshot()).background.source, 'probe')
  assert.equal(readDefaults(view, 1).background.reason, 'missing')
  session.invalidate('theme')
  assert.equal(session.snapshot().readUnbound(bg), undefined)
  assert.equal(readDefaults(session.snapshot()).background.reason, 'missing')
  assert.equal(readDefaults(view).background.status, 'reported')
  h.clean()
})

test('Observed host colours retain component precision across an independent pane declaration', () => {
  const session = createSession(pane)
  const rgb = ['0','aBC','Def1']
  session.declare({...bg, rgb}, {responder: 1})
  rgb[0] = 'ff'
  session.inject({...bg, rgb}, {responder: 0})
  const held = readDefaults(session.snapshot(), 1)
  assert.deepEqual(held.background.bits, [4,12,16])
  assert.deepEqual(held.background.rgb, ['0','aBC','Def1'])
  assert.equal(held.background.source, 'declared')
  assert.equal(held.foreground.status, 'unknown')
  assert.equal(readDefaults(session.snapshot()).background.source, 'injected')
  session.attach(pane)
  assert.equal(readDefaults(session.snapshot(), 1).background.status, 'unknown')
  assert.throws(() => { held.background.bits[0] = 8 })
})

test('Missing layer hints alone cannot name the responder', () => {
  const session = createSession({output})
  session.inject({...bg, rgb: ['0','0','0']})
  assert.equal(readDefaults(session.snapshot()).background.reason, 'unattributed')
})
