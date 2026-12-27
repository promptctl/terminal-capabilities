import test from 'node:test'
import assert from 'node:assert/strict'
import {createSession,createDispatcher,planFrame,watchLayout,detectFrameWindow} from 'terminal-capabilities'

const target = {path:'direct',output:{kind:'browser'}}
const query = {kind:'mode',mode:2026}
const ready = {paired:true,owned:true,echo:false,paste:false,frameOpen:false,history:'ordered',buffered:'empty'}
const plan = (view,sink='panel',layout) => planFrame([{view,sink,layout}],{label:'first'})
const windowFor = (view,owner='none',state=ready) => detectFrameWindow(view,plan(view),state,owner)

test('first paint needs no query, inherited and unknown updates incur no close',()=>{
  const s=createSession(target)
  assert.equal(windowFor(s.snapshot()).update,'unsynchronised')
  s.declare({...query,status:'reset'})
  const view=s.snapshot()
  assert.equal(windowFor(view).update,'pair')
  assert.equal(windowFor(view,'inherited').probe,'defer')
  assert.equal(windowFor(view,'unknown').acquisition,undefined)
  assert.equal(windowFor(view,'none',{...ready,echo:true}).probe,'decline')
  assert.equal(windowFor(view,'none',{...ready,paste:true}).probe,'defer')
  s.declare({...query,status:'set'})
  assert.equal(windowFor(s.snapshot()).update,'preserve')
  assert.equal(windowFor(s.snapshot()).closePending,false)
})

test('a stale redraw still owes a close on the original writer, never a fallback',()=>{
  const s=createSession(target)
  s.declare({...query,status:'reset'})
  const v=s.snapshot(), layout=watchLayout({columns:80,rows:24,isTTY:true})
  const frame=plan(v,'panel',layout)
  const receipt=detectFrameWindow(v,frame,ready,'none').acquisition
  layout.refresh()
  assert.equal(detectFrameWindow(v,frame,ready,'none').acquisition,undefined)
  assert.equal(detectFrameWindow(v,frame,ready,receipt).update,'close-owned')
  const unavailable=detectFrameWindow(v,frame,{...ready,writable:false},receipt)
  assert.equal(unavailable.closePending,true)
  assert.equal(unavailable.update,'preserve')
  assert.equal(detectFrameWindow(v,plan(v,'stderr'),ready,receipt).update,'preserve')
  s.attach(target)
  const next=s.snapshot()
  assert.equal(windowFor(next,receipt).update,'preserve')
  assert.equal(detectFrameWindow(next,frame,ready,receipt).probe,'decline')
  layout.close()
})

test('the report and both controls need the same responder across a layer',()=>{
  const hop={kind:'layer',handles:{'frame.open':'native','frame.close':'native','frame.paint':'native'}}
  const s=createSession({...target,path:{hops:[hop],end:'display'}})
  s.declare({...query,status:'reset'})
  assert.equal(windowFor(s.snapshot()).acquisition,undefined)
  s.declare({...query,status:'reset'},1)
  assert.equal(windowFor(s.snapshot()).acquisition,undefined)
  s.declare({...query,status:'reset'},{responder:1})
  assert.equal(windowFor(s.snapshot()).update,'pair')
  const denied=createSession({...target,formatter:{'frame.close':'strip'}})
  denied.declare({...query,status:'reset'})
  assert.equal(windowFor(denied.snapshot()).acquisition,undefined)
})

test('open at delayed commit defers the request and keeps input live',async()=>{
  let commit,frameOpen=false,text=''
  const io=createDispatcher({inspect:()=>({...ready,frameOpen}),now:()=>0,schedule:()=>()=>{},
    write(q,begin){commit=begin;return ()=>{}},release:b=>text+=Buffer.from(b)})
  const session=createSession(target,io.owner)
  assert.equal(windowFor(session.snapshot()).probe,'eligible')
  const pending=session.probe(query)
  frameOpen=true
  assert.equal(commit(),false)
  io.feed(Buffer.from('a'))
  assert.equal((await pending).outcome.reason,'open-frame')
  assert.equal(text,'a')
  io.close()
})

test('releasing input preserves the outstanding close on that attachment alone',()=>{
  const s=createSession(target)
  s.declare({...query,status:'reset'})
  const view=s.snapshot(), frame=plan(view)
  const receipt=detectFrameWindow(view,frame,ready,'none').acquisition
  s.suspend()
  assert.equal(detectFrameWindow(s.snapshot(),frame,ready,receipt).update,'preserve')
  s.resume()
  s.declare({...query,status:'set'})
  assert.equal(detectFrameWindow(s.snapshot(),frame,ready,receipt).update,'close-owned')
  assert.equal(windowFor(createSession(target).snapshot(),receipt).update,'preserve')
})

test('neither a reset beyond an open pane nor an unrelated grid permits a pair',()=>{
  const hop={kind:'layer',handles:{'frame.open':'native','frame.close':'native','frame.paint':'native'}}
  const s=createSession({...target,path:{hops:[hop],end:'display'}})
  s.declare({...query,status:'set'},{responder:0})
  s.declare({...query,status:'reset'},{responder:1})
  assert.equal(windowFor(s.snapshot()).update,'preserve')
  assert.equal(windowFor(s.snapshot()).probe,'defer')
  const local=createSession({...target,scope:{target:'panel',recipient:'A',generation:1}})
  local.declare({...query,status:'reset'})
  const view=local.snapshot()
  const layout=watchLayout(()=>({columns:50,rows:24,recipient:'B'}))
  assert.equal(detectFrameWindow(view,plan(view,'panel',layout),ready,'none').probe,'decline')
  layout.close()
})

test('a writer can disappear between authorisation and commit',async()=>{
  let commit,writable=true
  class Writer {
    get writable(){return writable}
  }
  const state=Object.assign(new Writer(),ready)
  const io=createDispatcher({inspect:()=>state,now:()=>0,schedule:()=>()=>{},
    write(q,begin){commit=begin;return ()=>{}},release(){}})
  const request=io.owner.probe(query)
  writable=false
  assert.equal(commit(),false)
  assert.equal((await request).reason,'writer-unavailable')
  io.close()
})
