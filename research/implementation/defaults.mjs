import {readFileSync} from 'node:fs'
import {createSession, queryBytes, readDefaults} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [panes, kitty] = JSON.parse(readFileSync(0, 'utf8'))
const cases = []
async function compare(name, step, responder) {
  const h = fixture(true)
  const scope = {target: 'out', recipient: name, generation: 3}
  const path = name === 'direct' ? 'direct' : {hops: [{kind: 'unknown'}], end: 'display'}
  const session = createSession({scope, path, output: {kind: 'tty'}}, h.coordinator)
  const before = session.snapshot()
  const outcomes = []
  if (step) {
    for (const selector of [10,11]) {
      const pending = session.probe({kind: 'colour', selector}, {responder, timeoutMs: 150})
      const bytes = Buffer.from(step[selector].reply, 'hex')
      h.advance(bytes.length ? 7 : 150)
      if (bytes.length) h.send(bytes)
      const {outcome, applied} = await pending
      outcomes.push({kind: outcome.kind, applied})
    }
  } else {
    session.declare({kind: 'colour', selector: 10, rgb: ['F','a0','dEf']}, {responder})
  }
  const current = session.snapshot()
  session.invalidate('theme')
  const surfaces = view => (path === 'direct' ? [0] : [0,1]).map(at => readDefaults(view, at))
  const after = surfaces(session.snapshot())
  session.close()
  h.clean()
  cases.push({name, responder, outcomes, requests: h.writes.map(q => Buffer.from(queryBytes(q)).toString('hex')),
    before: surfaces(before), current: surfaces(current), after, status: session.snapshot().status})
}

for (const row of panes.rows) await compare(row.style, row.child, 0)
await compare('direct', kitty.runs.direct.child.steps[0], 0)
for (const at of [undefined,0,1]) await compare('layered', kitty.runs.tmux.child.steps[0], at)
await compare('host', null, 1)
console.log(JSON.stringify(cases))
