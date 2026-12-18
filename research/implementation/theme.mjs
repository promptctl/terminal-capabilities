import {readFileSync} from 'node:fs'
import {createSession, parseReply, readTheme} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [kitty, ,panes] = JSON.parse(readFileSync(0, 'utf8'))
const steps = kitty.runs.direct.child.steps
const target = {output: {kind: 'tty'}, path: {hops: [{kind: 'unknown'}], end: 'display'},
  scope: {target:'renderer', recipient:'terminal', generation:1}}
const pane = {responder: 0}, outer = {responder: 1}
const answer = step => Buffer.from(step[11].reply, 'hex')
const results = []
for (const change of ['current','theme','suspend','replace']) {
  for (const accepted of change === 'current' ? [true] : [true,false]) {
    const h = fixture(true)
    const session = createSession(target, h.coordinator)
    session.inject(parseReply(answer(panes.rows[4].child)), pane)
    const before = session.snapshot()
    const variants = view => [pane,outer].map(s => readTheme(view,s).variant)
    const frames = variants(before).map((variant, at) => [at,variant])
    h.state.frameOpen = true
    const denied = await session.refineTheme(outer)
    h.state.frameOpen = false
    const pending = session.refineTheme(outer)
    const joined = await session.refineTheme(outer)
    const bytes = answer(steps[0])
    h.advance(9)
    if (accepted) h.send(bytes)
    if (change === 'theme') session.invalidate({theme: 1})
    if (change === 'suspend') { session.suspend(); session.resume() }
    if (change === 'replace') session.attach({...target, scope: {...target.scope,generation:2}})
    if (!accepted) h.send(bytes)
    const {applied, outcome} = await pending
    const next = session.snapshot()
    const profile = readTheme(next, outer)
    if (applied && profile.defaults.generation === before.generation &&
        profile.variant !== frames[1][1]) frames.push([1,profile.variant])
    const references = []
    if (change === 'current') {
      for (const step of steps) {
        const cell = {...outer, reverse: step.inverse}
        const work = session.refineTheme(cell)
        if (step.inverse) h.send(Buffer.from(step[10].reply, 'hex'))
        const {kind} = await work
        const {variant, reason} = readTheme(session.snapshot(), cell)
        references.push({kind,variant,reason})
      }
    }
    const composite = readTheme(next, {...outer,transparent:true})
    session.close()
    h.clean()
    results.push({change, accepted, initial: variants(before), frames, next: variants(next),
      generation: next.generation, applied, outcome: outcome.kind, denied: denied.outcome.reason, joined: joined.kind,
      references, composite: composite.variant, writes: h.writes, returned: h.received().toString('hex')})
  }
}
console.log(JSON.stringify(results))
