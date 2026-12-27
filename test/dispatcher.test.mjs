import assert from 'node:assert/strict'
import test from 'node:test'
import {createDispatcher,createSession,watchLayout} from 'terminal-capabilities'

const cursor = {kind:'cursor'}, keys = {kind:'keyboard'}
const bytes = value => Buffer.from(value)
const state = {owned:true,paired:true,echo:false,paste:false,frameOpen:false,buffered:'empty',history:'ordered'}
function host(extra = {}) {
  const log = [], timers = new Set()
  const io = createDispatcher({
    now:()=>0, inspect:()=>state, schedule(at,fn){timers.add(fn);return ()=>timers.delete(fn)},
    write(q,start,done){ if (start()) done('sent'); return ()=>{} },
    release(chunk) {log.push(...chunk)}, ...extra
  })
  return {io, timers, text:()=>Buffer.from(log).toString()}
}

test('a split reply survives cancellation, with one claim and intact paste and keys',async()=>{
  let count = 0
  const {io,timers,text}=host({write(q,start,done){if(start()){count++;done('sent')}return ()=>{}}})
  const signal = new AbortController()
  const a = io.owner.probe(keys,{signal:signal.signal}), b = io.owner.probe(keys)
  const paste = 'x\x1b[200~\x1b[?4u\x1b[201~'
  io.feed(bytes(paste+'\x1b['))
  signal.abort()
  assert.equal(io.pending,2)
  io.feed(bytes('?0uy'))
  assert.equal((await a).kind,'cancelled')
  assert.equal((await b).reply.flags,0)
  assert.equal(count,1)
  assert.equal(timers.size,0)
  assert.equal(text(),paste+'y')
  io.feed(bytes('\x1b[?1u'))
  assert.equal(text(),paste+'y\x1b[?1u')
})

test('queued commit checks paste and input, and ambiguous CPR stays user input',async()=>{
  let commit
  const {io,text}=host({inspect:()=>({...state,cursor:'ambiguous'}),write(q,start){commit=start;return ()=>{}}})
  const queued = io.owner.probe(keys)
  io.feed(bytes('\x1b[200~'))
  assert.equal(commit(),false)
  assert.equal((await queued).reason,'paste')
  io.feed(bytes('\x1b[201~\x1b'))
  assert.equal((await io.owner.probe(keys)).reason,'buffered-input')
  io.feed(bytes('[1;2R'))
  assert.equal((await io.owner.probe(cursor)).reason,'cursor-key-overlap')
  assert.equal(text(),'\x1b[200~\x1b[201~\x1b[1;2R')
})

test('retire just cursor on layout refresh and preserve input after dispatcher disposal',async()=>{
  const layout = watchLayout({isTTY:true,columns:80,rows:24})
  const {io,text,timers} = host({layout})
  const reply = io.owner.probe(cursor), keyboard = io.owner.probe(keys)
  layout.refresh()
  assert.equal((await reply).kind,'retired')
  io.feed(bytes('\x1b[?0u'))
  assert.equal((await keyboard).kind,'reply')
  io.feed(bytes('x\x1b['))
  let next = ''
  io.handoff(b=>next+=Buffer.from(b))
  io.feed(bytes('1;2R\x1b'))
  assert.equal(text(),'x')
  assert.equal((await io.owner.probe(cursor)).reason,'unresolved-reply')
  io.close()
  io.close()
  io.feed(bytes('z'))
  assert.equal(next,'\x1b[1;2R\x1bz')
  assert.equal(timers.size,0)
  assert.ok(layout.refresh())
  layout.close()
})

test('a release callback cannot claim bytes already waiting in the same chunk',async()=>{
  let result, all=''
  const {io}=host({release(chunk){
    all+=Buffer.from(chunk)
    if(all==='x'){result=io.owner.probe(keys);io.feed(bytes('z'))}
  }})
  io.feed(bytes('x\x1b[?0uy'))
  assert.equal((await result).reason,'buffered-input')
  assert.equal(all,'x\x1b[?0uyz')
})

test('all prior exchanges retire before a disposer can feed the successor',async()=>{
  const {io,timers} = host({write(q,start,done){
    if (start()) done('sent')
    return ()=>{if(q.kind==='keyboard') io.feed(bytes('\x1b[1;2R'))}
  }})
  const a = io.owner.probe(keys), b = io.owner.probe(cursor)
  let next = ''
  io.handoff(chunk=>next+=Buffer.from(chunk))
  assert.deepEqual([(await a).kind,(await b).kind],['retired','retired'])
  assert.equal(next,'\x1b[1;2R')
  assert.equal(timers.size,0)
})

test('closing during a release preserves the old prefix before cleanup input',()=>{
  let all = ''
  const {io}=host({release(chunk){
    all+=Buffer.from(chunk)
    if (all==='x'){io.close();io.feed(bytes('z'))}
  }})
  io.feed(bytes('x\x1b['))
  assert.equal(all,'x\x1b[z')
})

test('a resize before either offer or session commit withdraws the old cursor',async()=>{
  const screen = {isTTY:true,columns:80,rows:24}
  const layout = watchLayout(screen)
  layout.subscribe(()=>io.feed(bytes('\x1b[4;80R')))
  const {io,text} = host({layout})
  const session = createSession({output:{kind:'tty'},path:'direct'},io.owner)
  const first = session.probe(cursor)
  screen.columns=40
  layout.refresh()
  assert.equal((await first).outcome.kind,'retired')
  assert.equal(text(),'\x1b[4;80R')
  io.owner.boundary()
  const second = session.probe(cursor)
  io.feed(bytes('\x1b[4;40R'))
  screen.columns=20
  layout.refresh()
  assert.equal((await second).applied,false)
  assert.equal(session.snapshot().read(cursor),undefined)
  io.close()
  layout.close()
})

test('width calibration on the same grid preserves cursor interest',async()=>{
  const context = {id:'terminal',font:'A',providers:[{name:'ascii',version:'1',measure:s=>s.length}]}
  const layout=watchLayout({isTTY:true,columns:20,rows:6},()=>({context}))
  const {io}=host({layout})
  const answer=io.owner.probe(cursor)
  assert.ok(layout.calibrate(layout.current,[{text:'a',cells:1}]))
  io.feed(bytes('\x1b[1;2R'))
  assert.equal((await answer).kind,'reply')
  io.close()
  layout.close()
})

test('the first resize subscriber can request the fresh grid before dispatcher notification',async()=>{
  const screen={isTTY:true,columns:80,rows:24}
  const layout=watchLayout(screen)
  let answer
  layout.subscribe(()=>{answer=session.probe({kind:'window',measure:'cells'})})
  const {io}=host({layout})
  const session=createSession({output:{kind:'tty'},path:'direct'},io.owner)
  screen.columns=40
  layout.refresh()
  io.feed(bytes('\x1b[8;24;40t'))
  assert.equal((await answer).applied,true)
  assert.deepEqual(io.owner.unresolved(),[])
  io.close()
  layout.close()
})

test('input during a grid refresh cannot certify the old column',async()=>{
  const screen={isTTY:true,columns:80,rows:24}
  const layout=watchLayout(screen,grid=>{
    if (grid.columns===40) io.feed(bytes('\x1b[4;80R'))
    return {}
  })
  const {io,text}=host({layout})
  const answer=io.owner.probe(cursor)
  screen.columns=40
  layout.refresh()
  assert.equal((await answer).kind,'retired')
  assert.equal(text(),'\x1b[4;80R')
  io.close()
  layout.close()
})
