import {closeSync, fstatSync, openSync, readFileSync, writeSync} from 'node:fs'
import {ReadStream} from 'node:tty'
import {createDispatcher, createSession, createPicker, queryBytes} from 'terminal-capabilities'

const pipe={platform:'posix',direction:'input',handle:'stdin',reader:'other',transport:'pipe',foreground:false}
const control={...pipe,handle:'control',transport:'pty',foreground:true,reader:'caller',isTTY:true,
  termios:{canonical:false,echo:false,signals:false,vmin:1,vtime:0}}
const target={output:{kind:'tty'},path:'direct',inputs:[pipe,control]}
const query={kind:'mode',mode:2004}
const readiness=()=>({paired:true,owned:true,echo:false,paste:false,frameOpen:false,history:'ordered',buffered:'empty'})

async function replay(data) {
  const released=[], events=[]
  const io=createDispatcher({inspect:readiness,now:()=>0,schedule:()=>()=>{},
    write(q,begin,report){if(begin())report('sent');return ()=>{}},
    release(b,event){released.push(...b);if(event)events.push(event)}})
  const session=createSession(target,io.owner)
  for(const mode of [1004,2004]) session.declare({kind:'mode',mode,status:'set'})
  const picker=createPicker(session.snapshot())
  const pending=io.owner.probe(query)
  for(const byte of Buffer.from(data))io.feed(Uint8Array.of(byte))
  for(const stimulus of ['focus-gained','focus-lost','paste-start','paste-end']){
    picker.observe({stimulus,callbacks:events})
  }
  io.feed(Buffer.from('\x1b[?2004;2$y'))
  const result={events,raw:Buffer.from(released).toString(),delivery:picker.current().events,
    accepted:(await pending).reply.status,restore:picker.exit().restore}
  session.close()
  io.close()
  return result
}

async function pick(fault){
  const tty=Number(process.env.TTY_FD), reader=new ReadStream(tty)
  const rows=readFileSync(0,'utf8').trimEnd().split('\n')
  const sample={pipes:[0,1].map(fd=>fstatSync(fd).isFIFO()),terminal:reader.isTTY,events:[]}
  function send(text,fail=false){
    const fd=fail?openSync('/dev/null','r'):tty
    const bytes=Buffer.from(text)
    try {if(writeSync(fd,bytes)!==bytes.length)throw Error('short write')}
    finally {if(fail)closeSync(fd)}
  }
  let accept, interrupt
  const selected=new Promise((resolve,reject)=>{accept=resolve;interrupt=reject})
  const action=[]
  const io=createDispatcher({inspect:readiness,now:()=>performance.now(),
    schedule(at,expire){const timer=setTimeout(expire,at-performance.now());return ()=>clearTimeout(timer)},
    write(q,begin,report){if(begin()){send(queryBytes(q));report('sent')}return ()=>{}},
    release(bytes,event){
      if(event)sample.events.push(event)
      action.push(...bytes)
      if(sample.events.includes('paste-end') && [13,27].includes(action.at(-1)))accept()
    }})
  const session=createSession(target,io.owner)
  const received=[]
  let waiting=true
  reader.on('data',bytes=>{
    if(waiting)received.push(...bytes)
    io.feed(bytes)
    // The fixture sends a final Escape only after the bracketed selection.
    if(sample.events.at(-1)==='paste-end' && bytes.at(-1)===27)io.flush()
  })
  try{
    const answer=await session.probe(query,{timeoutMs:2000,responder:0})
    waiting=false
    if(!answer.applied)throw Error('missing prior mode')
    const picker=createPicker(answer.snapshot)
    const {actions,input,modes}=picker.current()
    sample.received=Buffer.from(received).toString('hex')
    sample.prior=modes[2004].status
    sample.binding=input.raw.index
    const stop=()=>interrupt(Object.assign(Error('interrupted'),{code:'SIGINT'}))
    try{
      if(actions[2004]==='enable'){
        send('\x1b[?2004h')
        picker.report(2004,'enable','accepted')
      }else if(actions[2004]!=='inherited')throw Error('unsafe picker')
      process.on('SIGINT',stop)
      send('PICK',fault.includes('write'))
      await selected
      sample.action=Buffer.from(action).toString('hex')
      const match=/^\x1b\[200~([a-z]+)\x1b\[201~(\r|\x1b)$/.exec(Buffer.from(action).toString())
      sample.result=match[2]==='\r'?'accept':'cancel'
      if(sample.result==='accept')writeSync(1,rows.find(row=>row.startsWith(match[1]))+'\n')
    }catch(error){
      if(!['SIGINT','EBADF'].includes(error.code))throw error
      sample.result=error.code
    }finally{
      process.off('SIGINT',stop)
      for(const mode of picker.exit().restore){
        try{
          send('\x1b[?'+mode+'l',fault.includes('restore'))
          picker.report(mode,'disable','accepted')
        }catch(error){
          picker.report(mode,'disable','failed')
          sample.restoreError=error.code
        }
      }
      sample.outstanding=picker.current().restore
    }
    writeSync(2,JSON.stringify(sample))
  }finally{
    session.close()
    io.close()
    reader.destroy()
  }
}

if(process.argv[2]==='events'){
  const record=JSON.parse(readFileSync(0,'utf8'))
  const row=record.runs[0].result.log.find(step=>step.phase==='events')
  console.log(JSON.stringify([await replay(row.forwarded),await replay(row.suppressed)]))
}else await pick(process.argv[2])
