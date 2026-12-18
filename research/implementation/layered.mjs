import {readFileSync} from 'node:fs'
import {createSession, queryBytes, readPalette} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [live] = JSON.parse(readFileSync(0, 'utf8'))
const cases = []
for (const [handling, responder] of [['answered'],['native',1],['native']]) {
  const scope = {target:'child',recipient:'display',generation:1}
  const handles = {'palette.query':handling,'palette.set':'native'}
  const path = {end:'display',hops:[{kind:'layer',handles}]}
  const h = fixture(true)
  const session = createSession({scope,path,output:{kind:'tty'},observations:[
    {scope,operation:'palette.set',source:'host',kind:'permission',when:'before',value:'allow'}
  ]},h.coordinator)
  const pending = session.probe({kind:'palette',index:67},{responder,timeoutMs:30})
  h.advance(4)
  h.send(Buffer.from(live.runs.tmux.child.steps.custom.reply,'hex'))
  const {applied,snapshot} = await pending
  const {current,original,action,set} = readPalette(snapshot,67)
  cases.push({handles,responder,applied,current,original,action,at:set.delivery.at,
    requests:h.writes.map(q => Buffer.from(queryBytes(q)).toString('hex'))})
  session.close()
  h.clean()
}
console.log(JSON.stringify(cases))
