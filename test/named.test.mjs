import assert from 'node:assert/strict'
import test from 'node:test'
import {check, createSession, frameLimit, matchReply, parseReply, queryBytes, replyKey, snapshot} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const tn = {kind: 'capability', name: 'TN'}
const smulx = {kind: 'capability', name: 'Smulx'}
const dcs = body => Buffer.from('\x1bP' + body + '\x1b\\')
const output = {kind: 'tty'}
const scope = {target: 'stdout', generation: 2, recipient: 'display'}
const style = 'underline.curly'

test('XTGETTCAP matches the literal name and keeps response bytes inert', () => {
  assert.deepEqual(Buffer.from(queryBytes(tn)), dcs('+q544e'))
  assert.deepEqual(Buffer.from(queryBytes(smulx)), dcs('+q536d756c78'))
  assert.equal(replyKey(tn), 'capability/TN')
  assert.deepEqual(matchReply(tn, dcs('1+r544E=007f1bFF')), {
    kind: 'matched', key: replyKey(tn), reply: {...tn, status: 'value', valueHex: '007f1bFF'}})
  assert.deepEqual(parseReply(dcs('1+r544e=')), {...tn, status: 'value', valueHex: ''})
  assert.deepEqual(parseReply(dcs('1+r544e')), {...tn, status: 'present'})
  assert.deepEqual(parseReply(dcs('0+r536D756C78')), {...smulx, status: 'refused'})
  assert.equal(matchReply(tn, dcs('0+r746e')).reason, 'different-query')
  assert.equal(matchReply(tn, dcs('1+r536d756c78')).reason, 'different-query')
})

test('Only complete, bounded replies for one name can be claimed', () => {
  const valid = dcs('1+r544e=00')
  const valueHex = 'ff'.repeat((frameLimit - dcs('1+r544e=').length) / 2)
  assert.equal(parseReply(dcs('1+r544e=' + valueHex)).valueHex, valueHex)
  for (const frame of [valid.subarray(0, -1), Buffer.concat([valid, valid]), Buffer.concat([valid, Buffer.from('x')]),
    ...['0+r', '1+r=01', '0+r544e=00', '1+r544', '1+r544G', '1+r001b', '1+r544e=0', '1+r544e=zz',
      '1+r544e;536d756c78', '1+r544e=00;536d756c78=ff', '1+r544e=' + valueHex + '00'].map(dcs)]) {
    assert.equal(matchReply(tn, frame).reason, 'no-complete-reply')
  }
  for (const name of ['', '\x1b', 'é', 'x'.repeat(frameLimit), 42]) {
    assert.throws(() => queryBytes({...tn, name}), TypeError)
  }
  const session = createSession({output})
  for (const bad of [{status: 'value'}, {status: 'value', valueHex: 'z0'}, {status: 'value', valueHex: valueHex + '00'},
    {status: 'present', valueHex: ''}, {status: 'refused', valueHex: '01'}, {status: 'missing'}]) {
    assert.throws(() => session.inject({...tn, ...bad}), TypeError)
  }
  assert.equal(session.snapshot().read(tn), undefined)
})

test('Fragments, keys, malformed echoes and paste return to the input owner unless claimed', async () => {
  const h = fixture(true)
  const session = createSession({output}, h.coordinator)
  const waiting = session.probe(smulx)
  const answer = dcs('1+r536d756c78=1b5b343a336d')
  const keep = Buffer.concat([Buffer.from('key'), dcs('0+r544e'), dcs('1+r536d756c78=Z0'),
    dcs('1+r536d756c78;544e'), Buffer.from('\x1b[200~'), answer, Buffer.from('\x1b[201~\x1b[A')])
  for (const byte of Buffer.concat([keep, answer])) h.input.feed(Uint8Array.of(byte))
  const result = await waiting
  assert.equal(result.applied, true)
  assert.equal(result.snapshot.read(smulx).reply.valueHex, '1b5b343a336d')
  assert.deepEqual(h.received(), keep)
  h.clean()
})

test('Concurrent requests settle per name, with an explicit negative and one unanswered sibling', async () => {
  const h = fixture(true)
  const session = createSession({scope, output}, h.coordinator)
  const missing = {kind: 'capability', name: 'NoSuchC2'}
  const requests = [tn, smulx, missing].map(query => session.probe(query, {timeoutMs: 35}))
  assert.deepEqual(h.writes, [tn, smulx, missing])
  h.send(dcs('0+r4e6f537563684332'))
  h.send(dcs('1+r544E=787465726d'))
  const partial = dcs('1+r536d756c78').subarray(0, -1)
  h.send(partial)
  h.advance(35)
  const results = await Promise.all(requests)
  assert.deepEqual(results.map(r => r.outcome.kind), ['reply', 'timeout', 'reply'])
  const view = session.snapshot()
  assert.equal(view.read(tn).reply.valueHex, '787465726d')
  assert.equal(view.read(missing).reply.status, 'refused')
  assert.equal(view.read(smulx), undefined)
  assert.deepEqual(h.received(), partial)
  assert.deepEqual(h.coordinator.unresolved(), [replyKey(smulx)])
  h.clean()
})

test('A named reading belongs to one hop and attachment, independently of underline support', () => {
  const session = createSession({scope, output, path: {hops: [{kind: 'layer',
    handles: {[style]: 'native'}}], end: 'display'}})
  session.declare({...smulx, status: 'present'}, 1)
  session.inject({...smulx, status: 'refused'})
  const held = session.snapshot()
  assert.equal(held.read(smulx).reply.status, 'refused')
  assert.equal(held.read(smulx, 1).reply.status, 'present')
  assert.deepEqual(held.explain(style).advice.action, {kind: 'fallback', text: 'plain', cause: 'support.missing'})
  session.attach({output})
  assert.equal(session.snapshot().read(smulx), undefined)
  assert.equal(held.read(smulx).generation, 2)
})

test('A scoped style claim needs a working route, willing recipient and no denial', () => {
  const claim = {scope, operation: style, when: 'before', source: 'measurement', kind: 'support', value: true}
  const target = {output, scope, observations: [claim]}
  assert.deepEqual(check(style, target).action, {kind: 'use', encoding: style})
  const screen = {kind: 'screen', profile: 'E04', version: '4.00.03'}
  assert.equal(check(style, {...target, path: {hops: [screen], end: 'display'}}).action.cause, 'path.transformed')
  assert.equal(check(style, {...target, path: 'unknown'}).action.cause, 'path.unknown')
  assert.equal(check(style, {...target, overlap: 'machine'}).action.text, 'reroute')
  const denied = {...claim, kind: 'permission', value: 'deny'}
  assert.equal(check(style, {...target, observations: [claim, denied]}).action.cause, 'permission.denied')
  const view = snapshot({...target, observations: [claim, {...claim, value: false}]})
  assert.equal(view.explain(style).advice.action.cause, 'support.conflict')
  assert.equal(view.correct(1, claim).check(style).action.kind, 'use')
})
