import {readFileSync} from 'node:fs'
import {createSession, parseReply, queryBytes, readTheme} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [calibration, observed] = JSON.parse(readFileSync(0,'utf8'))
const cases = []
const bytes = step => Buffer.from(step.reply,'hex')
const query = {kind:'palette',index:67}
const osc = value => '\x1b]4;67;'+value+'\x1b\\'
const hex = raw => Buffer.from(raw).toString('hex')

for (const [route,{child}] of Object.entries(observed.runs)) {
  // [LAW:domain-language] Address the effective child recipient, without naming an outer parser.
  const scope = {target:'child',recipient:route,generation:1}
  const sample = key => parseReply(bytes(calibration.runs[route].child.steps[key])).rgb
  const trial = {scope,index:67,responder:0,baseline:sample('custom'),requested:['abab','cdcd','efef'],
    changed:sample('changed'),popped:sample('popped'),preview:sample('preview'),recovered:sample('recovered')}
  for (const event of child.trials) {
    const h = fixture(true)
    const session = createSession({scope,output:{kind:'tty'},observations:[
      {scope,operation:'palette.set',source:'host',when:'before',kind:'permission',value:'allow'}
    ]},h.coordinator)
    const theme = reverse => readTheme(session.snapshot(),{responder:0,reverse}).variant
    const first = theme(false)
    for (const selector of [10,11]) session.inject(parseReply(bytes(child.start[selector])),{responder:0})
    const normal = theme(false), reverse = theme(true)
    const pending = session.probe(query,{responder:0,timeoutMs:300})
    h.advance(5)
    h.send(bytes(event.stages.initial.entry))
    const {applied} = await pending
    if (!applied) throw Error('unavailable original')
    const change = session.appearance.acquire({operation:'palette.set',scope,index:67,trial,ownership:'exclusive'})
    if (change.kind !== 'change') throw Error(change.cause)
    const commands = []
    function write(step) {
      const raw = hex(osc(step.kind === 'set' ? '#abcdef' : 'rgb:'+step.original.rgb.join('/')))
      const declined = event.refuse && step.kind === 'restore'
      commands.push({kind:step.kind,attempt:raw,delivered:declined ? '' : raw})
      if (!step.report(declined ? 'not-written' : 'written')) throw Error('retired')
    }
    try {
      write(change.next())
      if (event.interrupt) throw new Error('controlled interruption')
    } catch (error) {
      if (error.message !== 'controlled interruption') throw error
    } finally {
      // Only the ordered host event is available here, even for a visually identical takeover.
      if (event.notified) change.changed('superseded')
      change.release()
      const restore = change.next()
      if (restore) write(restore)
    }
    cases.push({route,interrupt:event.interrupt,notified:event.notified,refuse:event.refuse,
      first,normal,reverse,requests:h.writes.map(q => Buffer.from(queryBytes(q)).toString('hex')),
      commands,status:change.status(),handoff:session.appearance.handoff()})
    session.close()
    h.clean()
  }
}
console.log(JSON.stringify(cases))
