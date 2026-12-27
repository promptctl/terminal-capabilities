import assert from 'node:assert/strict'
import test from 'node:test'
import {createDispatcher,watchLayout} from 'terminal-capabilities'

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
