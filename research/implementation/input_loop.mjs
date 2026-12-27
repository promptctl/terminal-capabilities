import {PassThrough} from 'node:stream'
import {readFileSync} from 'node:fs'
import {createDispatcher, createSession, watchLayout, queryBytes} from 'terminal-capabilities'

const [record, pilot] = JSON.parse(readFileSync(0,'utf8'))
const prompt = record.result.find(r => r.trial === 'prompt')
const [paste, response, suffix] = prompt.timeline.filter(([kind]) => kind === 'receive')
const line = Buffer.from(pilot.trials.find(row => row.late).successor,'hex')
const reader = new PassThrough(), writer = new PassThrough()
const writes = [], primary = [], successor = []
let now = 0, timers = 0, active = 0
const screen = {isTTY:true, columns:80, rows:24}
const layout = watchLayout(screen)
const io = createDispatcher({
  layout, release: bytes => primary.push(...bytes),
  inspect: () => ({owned:true,paired:true,echo:false,frameOpen:false,paste:false,buffered:'empty',
    history:'ordered',cursor:'exclusive'}),
  now: () => now, schedule() { timers++; return () => timers-- },
  write(query, begin, report) {
    active++
    if (begin()) {
      writer.write(queryBytes(query))
      report('sent')
    }
    return () => active--
  }
})
reader.on('data',io.feed)
writer.on('data',bytes => {
  writes.push(bytes.toString('hex'))
  if (writes.length === 2) reader.write('\x1b[?0u')
})
const target = {output:{kind:'tty'},path:'direct',scope:{target:'panel',recipient:'A',generation:1}}
const session = createSession(target,io.owner)
const query = {kind:'mode',mode:2004}
const abort = new AbortController()
const first = session.probe(query,{signal:abort.signal}), second = session.probe(query)
reader.write(Buffer.from(paste[2],'hex'))
const bytes = Buffer.from(response[2],'hex')
reader.write(bytes.subarray(0,3))
const split = io.pending
abort.abort()
screen.columns = 65
layout.refresh()
now = response[1]
reader.write(Buffer.concat([bytes.subarray(3),Buffer.from(suffix[2],'hex')]))
const [{outcome:cancelled},{outcome:reply,applied}] = await Promise.all([first,second])
session.close()
const inline = await io.owner.probe({kind:'keyboard'})
const old = io.owner.probe({kind:'cursor'})
reader.write(line.subarray(0,2))
io.handoff(bytes => successor.push(...bytes))
const partial = io.pending
reader.write(line.subarray(2))
const next = await io.owner.probe({kind:'cursor'})
io.close()
const listeners = reader.listenerCount('data')
const live = layout.refresh()
layout.close()
reader.destroy()
writer.destroy()
const hex = bytes => Buffer.from(bytes).toString('hex')
console.log(JSON.stringify({writes,primary:hex(primary),successor:hex(successor),split,cancelled,reply,
  applied,inline,old:await old,partial,next,pending:io.pending,timers,active,listeners,live}))
