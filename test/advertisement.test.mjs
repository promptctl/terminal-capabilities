import test from 'node:test'
import assert from 'node:assert/strict'
import {createSession, queryBytes} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

test('E06 and E07 • a silent TN request cannot establish absence', () => {
  const request = Buffer.from(queryBytes({kind: 'capability', name: 'TN'})).toString('hex')
  for (const {child} of record('evidence/E06.json').cases) {
    const tn = child.probes.find(row => row.name === 'xtgettcap_tn')
    assert.equal(tn.request_hex.replaceAll(' ', ''), request)
    assert.equal(tn.outcome, 'silence')
    assert.ok(tn.elapsed_ns >= tn.window_ms * 1e6)
  }
  assert.equal(record('evidence/E07.json').probes.find(p => p.request_hex === request).reply_hex, '')
})

test('F55 • the colour mark survives a silent Smulx request in the pane', async () => {
  for (const [route, {child}] of Object.entries(record('evidence/E50.json').runs)) {
    const trial = fixture(true)
    const session = createSession({output: {kind: 'tty'},
      scope: {target: 'stdout', generation: 1, recipient: route},
      terminfo: {status: 'found', origin: 'writer', term: child.term, values: {Smulx: 'local'}}}, trial.coordinator)
    const query = {kind: 'capability', name: 'Smulx'}
    const sample = child.named[1]
    assert.equal(Buffer.from(queryBytes(query)).toString('hex'), sample.sent)
    const pending = session.probe(query, {timeoutMs: 350})
    if (sample.reply) trial.send(Buffer.from(sample.reply, 'hex'))
    trial.advance(350)
    const {snapshot: view, outcome} = await pending
    assert.equal(outcome.kind, route === 'direct' ? 'reply' : 'timeout')
    assert.equal(view.read(query)?.reply.valueHex, route === 'direct' ? '5c455b343a25703125646d' : undefined)
    assert.equal(view.input.terminfo.lookup('Smulx').result.value, 'local')
    assert.equal(view.explain('underline.curly').advice.action.cause, 'support.missing')
    assert.deepEqual(child.screen.patches.slice(0, 3).map(patch => patch.red), [0, 210, 0])
    trial.clean()
  }
})
