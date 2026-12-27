import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession,createPicker,createDispatcher} from 'terminal-capabilities'

const raw={platform:'posix',direction:'input',handle:'tty',transport:'pty',foreground:true,
  isTTY:true,reader:'caller',termios:{canonical:false,echo:false,signals:false,vmin:1,vtime:0}}
function panel(paste='reset',inputs=[raw]){
  const s=createSession({output:{kind:'tty'},path:'direct',inputs})
  for(const mode of [1004,2004])s.declare({kind:'mode',mode,status:mode===1004?'reset':paste})
  return s
}

test('inherited framing, filtered blur, stale callbacks and reverse cleanup',()=>{
  const s=panel('set'), p=createPicker(s.snapshot())
  assert.equal(p.current().actions[2004],'inherited')
  assert.throws(()=>p.report(2004,'disable','accepted'))
  p.report(1004,'enable','accepted')
  const notify=p.observe
  notify({stimulus:'focus-lost',callbacks:['focus-gained']})
  assert.equal(p.current().events['focus-lost'],'filtered')
  assert.equal(p.current().events['focus-gained'],'unknown')
  assert.deepEqual(p.suspend().restore,[1004])
  p.report(1004,'disable','failed')
  assert.throws(()=>p.resume(panel().snapshot()))
  p.report(1004,'disable','accepted')
  p.resume(panel().snapshot())
  notify({stimulus:'focus-lost',callbacks:['focus-lost']})
  assert.equal(p.current().events['focus-lost'],'unknown')
  for(const mode of [2004,1004])p.report(mode,'enable','accepted')
  assert.deepEqual(p.exit().restore,[1004,2004])
  assert.throws(()=>p.resume(s.snapshot()))
})

test('uncertain reset needs fresh evidence on the same attachment',()=>{
  const s=panel(),p=createPicker(s.snapshot())
  p.report(2004,'enable','accepted')
  p.suspend()
  p.report(2004,'disable','uncertain')
  assert.deepEqual(p.recheck(s.snapshot()).recheck,[2004])
  assert.throws(()=>p.recheck(panel().snapshot()))
  s.declare({kind:'mode',mode:2004,status:'reset'})
  assert.deepEqual(p.recheck(s.snapshot()).recheck,[])
  assert.equal(p.resume(s.snapshot()).actions[2004],'enable')
  assert.equal(createPicker(panel('reset',[]).snapshot()).current().actions[2004],'decline')
})

test('fragments in a paste never become dispatchable focus or mode replies',async()=>{
  let all=''
  const events=[]
  const io=createDispatcher({now:()=>0,schedule:()=>()=>{},write(q,b,r){if(b())r('sent');return ()=>{}},
    inspect:()=>({owned:true,paired:true,paste:false,frameOpen:false,echo:false,history:'ordered',buffered:'empty'}),
    release(chunk,event){all+=Buffer.from(chunk);if(event)events.push(event)}})
  const reply=io.owner.probe({kind:'mode',mode:2004})
  const input='\x1b[I\x1b[200~x\x1b[O\x1b[?2004;1$y\x1b[201~\x1b[O'
  for(const byte of Buffer.from(input))io.feed(Uint8Array.of(byte))
  io.feed(Buffer.from('\x1b[?2004;2$y'))
  assert.equal((await reply).reply.status,'reset')
  assert.deepEqual(events,['focus-gained','paste-start','paste-end','focus-lost'])
  assert.equal(all,input)
  io.close()
})

test('stale or unbound reports cannot discharge a pending restoration',()=>{
  const s=panel()
  const layered=createSession({output:{kind:'tty'},inputs:[raw],path:{end:'display',hops:[
    {kind:'layer',handles:{'paste.enable':'native','paste.disable':'native','paste.event':'native'}}]}})
  layered.declare({kind:'mode',mode:2004,status:'reset'},{responder:1})
  for(const [session,at] of [[s,0],[layered,1]]){
    const initial=session.snapshot(), p=createPicker(initial)
    p.report(2004,'enable','accepted')
    p.exit()
    p.report(2004,'disable','uncertain')
    session.invalidate({mode:2004})
    assert.deepEqual(p.recheck(session.snapshot()).recheck,[2004])
    assert.deepEqual(p.recheck(initial).recheck,[2004])
    if(at){
      session.declare({kind:'mode',mode:2004,status:'reset'},at)
      assert.deepEqual(p.recheck(session.snapshot()).recheck,[2004])
    }
    session.declare({kind:'mode',mode:2004,status:'reset'},{responder:at})
    assert.deepEqual(p.recheck(session.snapshot()).recheck,[])
  }
})

test('an uncertain enable remains visible on exit even if a later query says set',()=>{
  const s=panel(),p=createPicker(s.snapshot())
  p.report(2004,'enable','uncertain')
  s.declare({kind:'mode',mode:2004,status:'set'})
  p.recheck(s.snapshot())
  assert.deepEqual(p.exit().recheck,[2004])
  assert.deepEqual(p.exit().restore,[])
})

test('an externally marked paste cannot announce focus',()=>{
  let all=''
  const io=createDispatcher({inspect:()=>({paste:true}),release(bytes,event){
    assert.equal(event,undefined)
    all+=Buffer.from(bytes)
  }})
  io.feed(Buffer.from('\x1b[I\x1b[O'))
  assert.equal(all,'\x1b[I\x1b[O')
  io.close()
})

test('a report from before the disable attempt cannot make the inverse retryable',()=>{
  const s=panel(),p=createPicker(s.snapshot())
  p.report(2004,'enable','accepted')
  s.declare({kind:'mode',mode:2004,status:'set'})
  const before=s.snapshot()
  p.recheck(before)
  p.exit()
  p.report(2004,'disable','uncertain')
  assert.deepEqual(p.recheck(before).recheck,[2004])
  s.declare({kind:'mode',mode:2004,status:'set'})
  assert.deepEqual(p.recheck(s.snapshot()).restore,[2004])
})
