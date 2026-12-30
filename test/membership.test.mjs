import assert from 'node:assert/strict'
import test from 'node:test'
import {capability, connectTerminal, createDispatcher, modeCapability, watchAudience} from 'terminal-capabilities'

const display = {build: {product: 'xterm.js', version: '6.0.0'}}
const output = {kind: 'browser', columns: 80, rows: 24}
const writer = {output}
const link = {operation: 'hyperlink', payload: Uint8Array.of(65), reply: 'none'}
const query = {kind: 'mode', mode: 2004}
const reset = {...query, status: 'reset'}
const complete = (...members) => ({members, complete: true})

function member(connection, recipient, generation = 1, destination = {writer, display, layers: []}) {
  return {connection, scope: {target: 'output', recipient, generation}, recipient: {destination, channel: 'paired'}}
}

test('same-size replacement retires an old query and keeps the other member active', async () => {
  const released = []
  const dispatcher = createDispatcher({
    now: () => 0,
    inspect: () => ({owned: true, paired: true, echo: false, paste: false, frameOpen: false, buffered: 'empty', history: 'ordered'}),
    schedule: () => () => {},
    write(_query, begin, end) { if (begin()) end('sent'); return () => {} },
    release: bytes => released.push(...bytes)
  })
  const a = connectTerminal({output})
  const b = connectTerminal({output}, {dispatcher})
  const old = {writer, display: {build: {product:'alacritty',version:'0.10.1'}}, layers: []}
  const first = member(a, 'A'), second = member(b, 'B', 1, old)
  const live = watchAudience(complete(first, second))
  a.declare(reset)
  const aID = a.current().session.attachmentId
  const snapshots = [], next = []
  const remove = a.subscribe(modeCapability(2004), answer => snapshots.push(answer.result))
  const stop = b.subscribe(capability('hyperlink'), () => next.push(live.choose(link).action.kind))
  assert.deepEqual(live.choose(link).action, {kind:'common', encoding:'text'})
  const pending = b.probe(query)
  live.update(complete(first, member(b, 'C', 2)))
  assert.equal(b.current().geometry.columns,80)
  assert.equal(b.current().session.generation,2)
  assert.equal(next.at(-1),'decline')
  dispatcher.feed(Buffer.from('\x1b[?2004;1$yz\x1b[200~NEXT\x1b[201~'))
  assert.equal((await pending).applied,false)
  assert.equal(Buffer.from(released).toString(),'\x1b[?2004;1$yz\x1b[200~NEXT\x1b[201~')
  assert.deepEqual(live.choose(link).action,{kind:'common',encoding:'native'})
  assert.equal(a.current().session.attachmentId,aID)
  assert.deepEqual(snapshots,['reset'])
  remove();stop()
  live.close()
  a.close();b.close();dispatcher.close()
})

test('partial enumeration, detach and reattachment distinguish membership from ordering', () => {
  let reads = 0, changes = 0
  const a = connectTerminal({output}), b = connectTerminal({output})
  const reported = {writer:{get output(){reads++; return output}}, layers: [],
    display:{replies:[{kind:'version',identity:'VTE(7600)'}]}}
  const first = member(a,'A',1,reported), second = member(b,'B')
  const live=watchAudience(complete(first,second))
  const remove=live.subscribe(()=>changes++)
  const id=a.current().session.attachmentId
  const old=b.current().session.attachmentId
  assert.equal(reads,1)
  a.declare(reset)
  assert.equal(a.read(capability('hyperlink')).result.support,'supported')
  assert.equal(live.choose(link).action.encoding,'native')
  live.update(complete(second,first))
  assert.equal(reads,1)
  assert.equal(b.current().session.attachmentId,old)
  live.update({complete:false,members:[first]})
  assert.equal(live.choose(link).reasons[0].rule,'audience.unknown')
  assert.equal(b.current().session.status,'attached')
  live.update(complete(first))
  assert.equal(b.current().session.status,'suspended')
  live.update(complete(first,member(b,'B',2)))
  assert.equal(b.current().session.generation,2)
  assert.notEqual(b.current().session.attachmentId,old)
  assert.equal(a.current().session.attachmentId,id)
  assert.ok(changes >= 4)
  assert.throws(()=>live.update(complete(first,first)), /Duplicate/)
  assert.equal(live.choose(link).action.kind,'decline')
  remove();live.close()
  assert.equal(live.choose(link).action.kind,'decline')
  a.close();b.close()
})

test('an external attachment change invalidates the old plan and a nested update settles in order', () => {
  const a = connectTerminal({output})
  const first = member(a,'A'), second = member(a,'B',2), third = member(a,'C',3)
  const live = watchAudience(complete(first))
  let queued = false
  const stop = a.subscribe({select: ({session}) => ({status:'available', reasons:[], result:session.generation})}, ({result}) => {
    if (result !== 2) return
    assert.equal(live.choose(link).action.kind,'decline')
    queued = true
    live.update(complete(third))
  })
  live.update(complete(second))
  assert.equal(queued,true)
  assert.equal(a.current().session.generation,3)
  a.update({output,scope:{...third.scope,generation:4}})
  assert.equal(live.choose(link).action.kind,'decline')
  stop();live.close();a.close()
})

test('a committed callback error invalidates subscribers and remains tracked for cleanup', () => {
  const a=connectTerminal({output}), b=connectTerminal({output})
  const first=member(a,'A'), second=member(b,'B')
  const live=watchAudience(complete(first))
  const notices=[]
  live.subscribe(()=>notices.push(live.choose(link).action.kind))
  b.subscribe({select:({session})=>({status:'available',result:session.generation,reasons:[]})}, ({result})=>{
    if (result===1) throw Error('host observer failed')
  })
  assert.throws(()=>live.update(complete(first,second)), /Capability listener failed/)
  assert.deepEqual(notices,['decline'])
  assert.equal(b.current().session.generation,1)
  live.close()
  assert.equal(b.current().session.status,'suspended')
  a.close();b.close()
})

test('only an attributed live reply upgrades a display query', () => {
  const a=connectTerminal({output})
  const live=watchAudience(complete(member(a,'A',1,{writer,layers:[]})))
  const request={operation:'cursor.query',payload:Uint8Array.of(27,91,54,110),reply:'required'}
  const reply={kind:'cursor',row:5,column:10}
  a.declare(reply)
  assert.equal(live.choose(request).action.kind,'decline')
  a.declare(reply,{responder:0})
  assert.equal(live.choose(request).action.encoding,'native')
  live.close();a.close()
})

test('retire a removed owner before a successor on the same dispatcher starts', async () => {
  const released=[]
  const bytes=Buffer.from('[?2004;1$yNEXT')
  const dispatcher=createDispatcher({
    now:()=>0,inspect:()=>({owned:true,paired:true,echo:false,paste:false,frameOpen:false,buffered:'empty',history:'ordered'}),
    schedule:()=>()=>{}, write(_query,begin,end){if(begin())end('sent');return ()=>{}},
    release:chunk=>released.push(...chunk)
  })
  const a=connectTerminal({output},{dispatcher}), b=connectTerminal({output},{dispatcher})
  const live=watchAudience(complete(member(a,'A')))
  const pending=a.probe(query)
  b.subscribe({select:({session})=>({status:'available',result:session.generation,reasons:[]})}, ({result})=>{
    if (result===1) dispatcher.feed(bytes)
  })
  live.update(complete(member(b,'B')))
  assert.equal((await pending).outcome.kind,'retired')
  assert.deepEqual(Buffer.from(released),bytes)
  live.close();a.close();b.close();dispatcher.close()
})

test('nested notification supersedes its previous publication', () => {
  const a=connectTerminal({output})
  const live=watchAudience(complete(member(a,'A')))
  const seen=[]
  live.subscribe(()=>{if (a.current().session.generation===2) live.update(complete(member(a,'C',3)))})
  live.subscribe(()=>seen.push(a.current().session.generation))
  live.update(complete(member(a,'B',2)))
  assert.deepEqual(seen,[3])
  live.close();a.close()
})
