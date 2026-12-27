import {createSession, detectGestures, parseReply, watchLayout} from 'terminal-capabilities'
import {facts, observe} from './widget.mjs'

const [matrix,exits]=facts.records
const scope={target:'panel',recipient:'editor',generation:1}
const raw={platform:'posix',direction:'input',handle:'control',reader:'caller',isTTY:true,
  transport:'pty',foreground:true,termios:{canonical:false,echo:false,signals:false,vmin:1,vtime:0}}
const read=rows=>rows.map(row=>parseReply(Buffer.from(row.reply_hex,'hex')))
function session(entry,denied=false){
  const s=createSession({output:{kind:'browser'},path:'direct',scope,inputs:[denied?{...raw,reader:'denied'}:raw]})
  for(const reply of entry)s.inject(reply)
  return s
}

// The receiving editor decodes the child stream independently of the detector.
function callbacks(bytes,geometry,pixel){
  const text=bytes.toString('latin1')
  return [...text.matchAll(/\x1b\[(?:M(...)|<(\d+);(\d+);(\d+)(M|m))/gs)].map(m=>{
    const [bits,x,y]=m[1]?[...m[1]].map(c=>c.charCodeAt(0)-32):m.slice(2,5).map(Number)
    const modifiers=['shift','alt','control'].filter((_,i)=>bits & (4<<i))
    const kind=bits&64?'wheel':bits&32?((bits&3)===3?'move':'drag'):
      m[5]==='m' || m[1]&&(bits&3)===3?'release':'press'
    const at=pixel?{column:1+Math.trunc(x*geometry.cols/geometry.width),
      row:1+Math.trunc(y*geometry.rows/geometry.height)}:{column:x,row:y}
    return {kind,at,modifiers,bytes:Buffer.from(m[0],'latin1')}
  })
}

function run(row){
  const {app,samples}=row
  function segment(name){
    const seq=row.stimuli.find(event=>event.id===name).segment
    return Buffer.from(app.segments.find(s=>s.index===seq).input_hex,'hex')
  }
  const entry=read(app.queries_before), active=read(app.queries_after_set),restored=read(app.cleanup)
  const pixel=active.some(r=>r.mode===1016&&r.status==='set')
  const writer={kind:'browser'}
  function resize({geometry:g}){
    Object.assign(writer,{columns:g.cols,rows:g.rows,cellPixels:{width:g.cellCss[0],height:g.cellCss[1],unit:'css'}})
  }
  resize(samples.press)
  const layout=watchLayout(writer)
  const s=session(entry),view=s.snapshot()
  function trials(name,sample=samples.press){
    const stimuli={'drag-down':['press'],'drag-move':['drag'],'drag-release':['release'],motion:['move'],wheel:['wheel','wheel']}
    const expected=stimuli[name] ?? ['press','release']
    return callbacks(segment(name),sample.geometry,pixel).map(({bytes,...callback},i)=>({
      scope,attempt:name.startsWith('drag-')?'drag':name,layout:layout.current,active,restored,pixels:{unit:'css',origin:0},bytes,callback,
      stimulus:expected[i],modifiers:name==='control-click'?['control']:[]
    }))
  }
  const click=trials('press-release')
  const rows=[...click,...['motion','drag-down','drag-move','drag-release','wheel','control-click'].flatMap(n=>trials(n))]
  const keys=[]
  if(segment('keyboard-control').toString()==='x')keys.push('cancel')
  const detector=detectGestures(view,layout,rows)
  const choices=['press','release','drag','move','wheel'].map(name=>detector.choose(name).action.kind)
  const selected=detector.choose('press')
  function item(answer,pair,sample){
    const point=pair[0]?.callback.at
    const {position:p,geometry:g}=sample
    const hit=point && Math.floor(p.x/g.cellCss[0])+1===point.column && Math.floor(p.y/g.cellCss[1])+1===point.row
    return {cell:point,accepted:answer.action.kind==='track'&&hit?'bravo':null,request:answer.action.request}
  }
  const before=item(selected,click,samples.press)
  const reserved=click.map(t=>({...t,reservedBy:'host'}))
  const missing=click.map(t=>t.stimulus==='release'?{...t,callback:undefined}:t)
  const control=trials('control-click')
  const modified=detector.choose('press',['control']).action.kind
  const deny=session(entry,true)
  const denied=detectGestures(deny.snapshot(),layout,reserved).choose('press')
  const fallback=trials=>detectGestures(view,layout,trials).choose('press').action.kind
  const interventions={reserved:fallback(reserved),lost:fallback(missing),denied:denied.action.kind,
    keyboard:denied.keyboard.kind,modified,control:control[0]?.callback.modifiers}
  resize(samples.resized)
  layout.refresh()
  const stale=detector.choose('press').action.kind
  const moved=trials('resized-click',samples.resized)
  const after=item(detectGestures(view,layout,moved).choose('press'),moved,samples.resized)
  delete writer.cellPixels
  layout.refresh()
  const unscaled=fallback(trials('resized-click',samples.resized))
  layout.close()
  s.close()
  deny.close()
  return {id:row.id,path:row.route,before,after,stale,unscaled,choices,interventions,keys}
}

await observe(async({page,open,send,dispose})=>{
  const comparisons=matrix.cases.filter(c=>c.id!=='reset-control').map(run)
  const transitions=[]
  for(const name of ['owned','inherited','omitted']){
    await open(32,8)
    if(name==='inherited')await send('\x1b[?1003h\x1b[?1006h')
    const box=await page.locator('.xterm-screen').boundingBox()
    await page.mouse.move(box.x+box.width*3.5/32,box.y+box.height*2.5/8)
    const take=()=>page.evaluate(()=>window.reads.splice(0))
    async function click(){
      await take()
      await page.mouse.down()
      await page.mouse.up()
      return take()
    }
    const baseline=await click()
    const modes=[]
    for(const n of [1000,1002,1003,1006,1016])modes.push(parseReply(Buffer.from((await send('\x1b[?'+n+'$p')).reply)))
    const s=session(modes)
    const layout=watchLayout({kind:'browser',columns:32,rows:8})
    const prior=exits.trials.find(r=>r.scenario==='encoding')
    const reports=r=>r.reports.map(text=>parseReply(Buffer.from(text)))
    const trial=prior.active.click.map((text,index)=>{
      const bytes=Buffer.from(text)
      const [{kind,at,modifiers}]=callbacks(bytes,null,false)
      return {scope,attempt:'editor',layout:layout.current,bytes,stimulus:index?'release':'press',modifiers:[],callback:{kind,at,modifiers},
        active:reports(prior.active),restored:reports(prior.next)}
    })
    const plan=detectGestures(s.snapshot(),layout,trial).choose('press')
    const sent=[]
    const change=async op=>{
      const [, ,mode,change]=op.split('.')
      const text='\x1b[?'+mode+(change==='enable'?'h':'l')
      sent.push(text)
      await send(text)
    }
    const pair=plan.action.tracking?.action
    if(pair)for(const op of pair.operations)await change(op)
    let active,keyboard
    try{
      active=await click()
      await page.keyboard.press('x')
      keyboard=await take()
      throw Error('interrupt')
    }catch(e){
      if(e.message!=='interrupt')throw e
    }finally{
      if(pair && name!=='omitted')for(const op of pair.finally)await change(op)
    }
    const next=await click()
    transitions.push({name,baseline,active,keyboard,next,sent,decision:plan.action.kind,disposed:await dispose()})
    layout.close()
    s.close()
  }
  return {comparisons,transitions}
})
