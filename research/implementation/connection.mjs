import {spawnSync, execFileSync} from 'node:child_process'
import {readFileSync, writeSync, readSync} from 'node:fs'
import {isatty} from 'node:tty'
import {join} from 'node:path'
import {EventEmitter} from 'node:events'
import {capability, connectTerminal, createDispatcher, createPicker, defaultsCapability, detectGeometry,
  detectGestures, geometryCapability, interpretKeyboard, linkProviderCapability, modeCapability, parseReply,
  planFrame, queryBytes, readCapability, snapshot, systemAppearanceCapability, watchLayout} from 'terminal-capabilities'
import {draw, diagnostic} from './renderer.mjs'

const paste = {kind:'mode',mode:2004}
const machine = {role:'machine',output:{kind:'pipe'}}
const ops = [1000,1002,1003,1006,1016]
const begin = process.hrtime.bigint()
const elapsed = () => Number(process.hrtime.bigint()-begin)
const observeAnswer = (result,rule) => ({result,status:'available',reasons:[{rule,evidence:[]}]})

async function dashboard(master,tty) {
  const {foreground,termios,fixture}=JSON.parse(readFileSync(0,'utf8'))
  const app={pipes:[isatty(0),isatty(1)],terminal:isatty(tty),wire:[],events:[],widths:[],modes:[],keys:[],counts:[]}
  const device=new EventEmitter(), timers=new Set()
  const scope={target:'ui',recipient:'panel',generation:1}
  const endpoint={direction:'output',platform:'posix',transport:'pty',isTTY:isatty(tty),handle:'ui',display:'panel'}
  const reader={...endpoint,direction:'input',handle:'keys',reader:'caller',foreground,termios}
  const target={scope,path:'direct',output:{endpoint},inputs:[reader]}
  const stty=(...args)=>execFileSync('/bin/stty',args,{stdio:[tty,'pipe','pipe'],encoding:'utf8'})
  const layout=watchLayout(()=>{
    const [rows,columns]=stty('size').trim().split(/\s+/).map(Number)
    return detectGeometry({...target.output,columns,rows})
  })
  function transfer(from,to,source) {
    const bytes=Buffer.from(source)
    writeSync(from,bytes)
    const observed=Buffer.alloc(bytes.length)
    for(let i=0;i<bytes.length;)i+=readSync(to,observed,i,bytes.length-i)
    return observed
  }
  const send=data=>app.wire.push([elapsed(),transfer(tty,master,data).toString()])
  const feed=data=>device.emit('data',transfer(master,tty,data))
  const io=createDispatcher({layout,now:()=>8,inspect:()=>({owned:true,paired:true,echo:termios.echo,
    paste:false,frameOpen:false,buffered:'empty',history:'ordered'}),
    schedule(at,fn){timers.add(fn);return ()=>timers.delete(fn)},
    write(q,start,end){if(start()){send(queryBytes(q));end('sent')}return ()=>{}},
    release(bytes,event){app.keys.push(...bytes);if(event)app.events.push(event)}
  })
  device.on('data',io.feed)
  const count=()=>app.counts.push([device.listenerCount('data'),timers.size])
  count()
  const wrong=connectTerminal({...target,inputs:[{...reader,display:'another'}]},{dispatcher:io})
  app.refusal=(await wrong.probe(paste)).outcome
  wrong.close()
  const c=connectTerminal(target,{dispatcher:io})
  const stop=c.subscribe(modeCapability(2004),a=>app.modes.push([a.status,a.result]))
  c.subscribe(geometryCapability(),a=>app.widths.push(a.result.columns))
  count()
  app.before=app.wire.length
  app.machine=readCapability(machine,capability('text')).result.action
  app.reader=c.read(capability('input.raw')).result.action
  const frame=planFrame([{sink:'stdout',view:snapshot(machine)},{sink:'tty',view:c.current().session,layout}],{label:'READY'})
  app.frame=[frame.index,frame.action.kind,frame.theme.variant]
  if(frame.index===1)send(frame.label)
  const controller=new AbortController()
  const a=c.probe(paste,{signal:controller.signal}),b=c.probe(paste)
  feed(Buffer.from(fixture.lookalike,'hex'))
  feed(fixture.reset.slice(0,5))
  stty('rows','8','columns','32')
  layout.refresh()
  app.grid=c.current().geometry
  controller.abort()
  feed(fixture.reset.slice(5))
  app.shared=[(await a).outcome.kind,(await b).outcome.kind]
  const keyboard=c.probe({kind:'keyboard'})
  feed(fixture.flags)
  app.keyboard=interpretKeyboard((await keyboard).outcome)
  const picker=createPicker(c.current().session)
  if(picker.current().actions[2004]==='enable'){
    send('\x1b[?2004h')
    picker.report(2004,'enable','accepted')
  }
  const parse=text=>parseReply(Buffer.from(text))
  for(const reply of fixture.entry)c.declare(parse(reply))
  const trials=fixture.click.map((s,i)=>{
    const kind=i?'release':'press'
    const [,x,y]=s.match(/<0;(\d+);(\d+)[mM]/)
    return {scope,layout:layout.current,attempt:'widget',stimulus:kind,modifiers:[],bytes:Buffer.from(s),
      callback:{kind,at:{column:+x,row:+y},modifiers:[]},active:fixture.active.map(parse),restored:fixture.restored.map(parse)}
  })
  const mouse=detectGestures(c.current().session,layout,trials).choose('press')
  app.mouse=mouse.action.kind
  const change=op=>send('\x1b[?'+op.split('.')[2]+(op.endsWith('.enable')?'h':'l'))
  const tracking=mouse.action.tracking?.action
  const rows=['alpha','bravo','charlie']
  const route=text=>{
    const start=app.keys.length
    feed(text)
    return Buffer.from(app.keys.slice(start)).toString()
  }
  const selected=[]
  if(route(fixture.key)==='j')selected.push(rows[1])
  if(tracking) {
    for(const op of tracking.operations)change(op)
    const hit=route(fixture.click.join('')).match(/\x1b\[<0;\d+;(\d+)M/)
    if(hit)selected.push(rows[+hit[1]-2])
    for(const op of tracking.finally)change(op)
  }
  app.selected=selected
  send('\r\n'+selected.at(-1))
  for(const mode of picker.exit().restore){
    send('\x1b[?'+mode+'l')
    picker.report(mode,'disable','accepted')
  }
  app.outstanding=picker.current().restore
  stop()
  const pending=c.probe({kind:'mode',mode:1004})
  c.suspend()
  c.resume({...target,scope:{...scope,generation:2},formatter:{hyperlink:'strip'}})
  app.late=route(fixture.late)
  app.applied=(await pending).applied
  app.resumed=[c.current().session.generation,c.read(modeCapability(1004)).status,
    c.read(modeCapability(2004)).status,c.read(capability('hyperlink')).reasons[0].rule]
  c.close()
  count()
  const next=[]
  io.handoff(bytes=>next.push(...bytes))
  feed(fixture.next)
  app.line=Buffer.from(next).toString()
  device.off('data',io.feed)
  io.close()
  layout.close()
  count()
  process.stdout.write(JSON.stringify({selected:selected.at(-1)})+'\n')
  process.stderr.write(JSON.stringify(app))
}

if(process.argv[2]==='dashboard') {
  await dashboard(+process.argv[3],+process.argv[4])
} else {
  const {facts,observe}=await import('./widget.mjs')
  const [history,shared,successor]=facts.records
  const {target,screen,samples}=history.result.cases['host/direct'].inputs
  await observe(async({page,open,send,dispose})=>{
    await open()
    const output=provider=>({endpoint:{platform:'browser',direction:'output',handle:'editor',
      widget:{columns:16,rows:6},handlers:{hyperlink:provider}}})
    const make=(provider,filter=false)=>({...target,output:output(provider),formatter:filter?{'margins.reset':'strip'}:{}})
    const layout=watchLayout(()=>detectGeometry(output('a')),()=>({samples,
      context:{id:'editor',font:'widget',providers:[{name:'fixture',version:'1',measure:s=>[...s].length+Number(s.includes('中'))}]}}))
    const c=connectTerminal(make('a'),{layout,systemAppearance:'light'})
    const updates=[],frames=[]
    let phase='first'
    const watch=(name,selector,project=a=>a.result)=>c.subscribe(selector,a=>updates.push([phase,name,project(a)]))
    const writer=view=>[{sink:'ui',view,layout,state:screen}]
    watch('action',{select({session}){return observeAnswer(planFrame(writer(session),diagnostic).action.kind,'draw')}})
    watch('grid',geometryCapability(),a=>[a.result.columns,a.result.rows])
    const stop=watch('provider',linkProviderCapability())
    watch('os',systemAppearanceCapability())
    watch('defaults',defaultsCapability(),a=>a.status)
    watch('paste',modeCapability(2004),a=>a.result)
    const paint=async filtered=>{
      const row={phase,wire:[]}
      const {frame}=await draw(writer(c.current().session),diagnostic,async(index,bytes)=>{
        const actual=filtered?bytes.replaceAll('\x1b[r',''):bytes
        row.wire.push(await send(actual))
      })
      row.action=frame.action.kind
      row.after=await send('NEXT')
      frames.push(row)
    }
    await paint(false)
    phase='mode'
    c.declare(parseReply(Buffer.from((await send('\x1b[?2004$p')).reply)))
    phase='provider'
    c.update(make('b'))
    phase='appearance'
    c.update(make('b'),'dark')
    phase='filter'
    c.update(make('b',true))
    await paint(true)
    phase='cancelled'
    stop()
    c.update(make('c',true))
    const embedded={updates,frames,provider:c.read(linkProviderCapability()).result,paste:c.read(modeCapability(2004)).result}
    c.close()
    embedded.borrowed=layout.refresh()
    layout.close()
    embedded.disposed=await dispose()

    await open(32,8)
    const report=async mode=>(await send('\x1b[?'+mode+'$p')).reply
    const reports=async()=>{const rows=[];for(const n of ops)rows.push(await report(n));return rows}
    const reset=await report(2004),late=await report(1004),entry=await reports()
    const take=()=>page.evaluate(()=>window.reads.splice(0))
    await page.keyboard.press('j')
    const key=(await take()).join('')
    await send('\x1b[?1000h\x1b[?1006h')
    const active=await reports()
    const box=await page.locator('.xterm-screen').boundingBox()
    await page.mouse.click(box.x+box.width*3.5/32,box.y+box.height*2.5/8)
    const click=await take()
    await send('\x1b[?1006l\x1b[?1000l')
    const restored=await reports()
    const pasted=async()=>{
      await page.evaluate(()=>window.term.paste('NEXT'))
      return (await take()).join('')+'\r'
    }
    const fixture={reset,late,entry,key,active,click,restored,next:await pasted(),flags:'\x1b[?0u',
      lookalike:shared.result.find(r=>r.trial==='prompt').bytes,
      successor:successor.trials.find(r=>r.late).successor}
    const trial=spawnSync('python3',['-IB',join(process.argv[2],'../implementation/connection.py'),'dashboard',process.execPath],
      {input:JSON.stringify(fixture),timeout:15000,encoding:'utf8'})
    if(trial.status!==0)throw Error(trial.stderr||String(trial.error))
    const node=JSON.parse(trial.stdout)
    const observed=[]
    for(const [,bytes] of node.app.wire)observed.push(await send(bytes))
    const after={paste:await report(2004),mouse:await reports(),next:await pasted(),disposed:await dispose()}
    return {embedded,fixture,node,observed,after}
  })
}
