import {readFileSync} from 'node:fs'
import {createSession, parseReply, queryBytes, readPalette} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [previous, live] = JSON.parse(readFileSync(0, 'utf8'))
const cases = []
for (const [recipient, run] of Object.entries(live.runs)) {
  const scope = {target: 'child', recipient, generation: 1}
  const query = {kind: 'palette', index: 67}
  const bytes = step => Buffer.from(step.reply, 'hex')
  const steps = run.child.steps
  for (const arm of ['lookup','measured','ungranted','unbound','late','deny']) {
    const h = fixture(true)
    const observations = []
    function permission(operation, value) {
      observations.push({scope, operation, kind: 'permission', source: 'host', when: 'before', value})
    }
    if (arm !== 'ungranted') permission('palette.set','allow')
    if (arm === 'deny') permission('palette.query','deny')
    const session = createSession({scope, observations, output: {kind: 'tty'}}, h.coordinator)
    const pending = session.probe(query, {responder: arm === 'unbound' ? undefined : 0, timeoutMs: 30})
    if (h.writes.length) {
      h.send(Buffer.from('\x1b]4;68;rgb:1/2/3\x07'))
      h.advance(arm === 'late' ? 31 : 4)
      h.send(bytes(previous.runs[recipient].child.steps.custom))
    }
    const {applied, outcome, snapshot} = await pending
    const lookup = readPalette(snapshot, 67)
    // [LAW:verifiable-goals] Supply independent calibration only after logging the unaided lookup.
    const sample = key => parseReply(bytes(steps[key])).rgb
    const result = arm === 'lookup' ? lookup : readPalette(snapshot, 67, {scope, index: 67, responder: 0,
      baseline: sample('custom'), requested: ['abab','cdcd','efef'], changed: sample('changed'),
      popped: sample('popped'), preview: sample('preview'), recovered: sample('recovered')})
    cases.push({recipient, arm, applied, outcome: outcome.kind, late: outcome.possibleLateReply,
      sent: h.writes.map(q => Buffer.from(queryBytes(q)).toString('hex')), returned: h.received().toString('hex'),
      original: lookup.original, first: lookup.action.kind, measured: result.measured,
      mutation: result.set.support, action: result.action})
    session.close()
    h.clean()
  }
}
console.log(JSON.stringify(cases))
