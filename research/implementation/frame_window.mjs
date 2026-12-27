import {createDispatcher, createSession, detectFrameWindow, parseReply, planFrame, queryBytes} from 'terminal-capabilities'
import {facts, observe} from './widget.mjs'

const query = {kind:'mode',mode:2026}
const target = {path:'direct',output:{kind:'browser'},scope:{target:'ui',recipient:'panel',generation:1}}
const ready = {owned:true,paired:true,paste:false,echo:false,frameOpen:false,buffered:'empty',history:'ordered'}
const frame = (view,sink='panel') => planFrame([{view,sink}],{label:'READY'})
const now = () => performance.now()

// Compare the text area against its own blank baseline and a neighbouring line.
async function patch(page) {
  const box = await page.locator('.xterm-screen').boundingBox()
  const clip = {x:Math.ceil(box.x), y:Math.ceil(box.y),width:Math.floor(box.width*5/16),height:Math.floor(box.height/3)}
  const png = await page.screenshot({clip})
  return page.evaluate(async src => {
    const img = new Image()
    img.src = 'data:image/png;base64,'+src
    await img.decode()
    const canvas = document.createElement('canvas')
    canvas.width=img.width
    canvas.height=img.height
    const ctx=canvas.getContext('2d')
    ctx.drawImage(img,0,0)
    const ink=y=>ctx.getImageData(0,y,img.width,Math.floor(img.height/2)).data
      .filter((v,i)=>i%4===0 && v>128).length
    return [ink(0),ink(Math.ceil(img.height/2))]
  },png.toString('base64'))
}

await observe(async ({page,open,send,dispose})=>{
  await open()
  const events = {}, keys = [], writes = []
  let pending, timers = 0
  const io=createDispatcher({
    now, inspect:()=>ready, schedule(){timers++;return ()=>timers--},
    release: b=>keys.push(...b),
    write(q,begin,report){
      if(begin()){
        events.commit=now()
        pending=send(Buffer.from(queryBytes(q)).toString()).then(result=>{
          events.received=now()
          return result.reply
        })
        report('sent')
      }
      return ()=>{}
    }
  })
  const session=createSession(target,io.owner)
  await send('\x1b[?25l')
  const baseline = await patch(page)
  const first=session.snapshot(), plan=frame(first)
  const initial=detectFrameWindow(first,plan,io.inspect(),'none')
  events.submit=now()
  const visible=await send(plan.text)
  const marked=await patch(page)
  events.observed=now()
  const answer=session.probe(query,{responder:0,timeoutMs:2000})
  const reply=await pending
  events.feed=now()
  io.feed(Buffer.from('x'+reply+'y'))
  const {outcome,snapshot:view}=await answer
  const update=detectFrameWindow(view,frame(view),io.inspect(),'none')
  if(update.update==='pair'){
    writes.push(await send('\x1b[?2026h'))
    ready.frameOpen=true
    try {
      writes.push(await send('\rDONE '))
      events.inside=(await session.probe({kind:'keyboard'})).outcome.reason
    } finally {
      const close=detectFrameWindow(view,frame(view),io.inspect(),update.acquisition)
      if(close.update==='close-owned') writes.push(await send('\x1b[?2026l'))
      ready.frameOpen=false
    }
  }
  session.close()
  io.close()
  const disposed=await dispose()
  const routes=[]
  for(const [path,{child}] of Object.entries(facts.records[0].runs)) {
    for(const sample of child.frames) {
      const s=createSession(path==='direct'?target:{...target,path:{hops:[{kind:'unknown'}],end:'display'}})
      s.inject(parseReply(Buffer.from(sample.pre,'hex')))
      const before=s.snapshot(), selected=frame(before)
      const advice=detectFrameWindow(before,selected,ready,'none')
      const actions=[]
      if(advice.acquisition){
        actions.push('open')
        try {
          if(!sample.interrupted)actions.push('draw')
        } finally {
          const close=detectFrameWindow(before,selected,{...ready,frameOpen:true},advice.acquisition)
          if(close.update==='close-owned') actions.push('close')
        }
      }
      s.inject(parseReply(Buffer.from(sample.before,'hex')))
      const inside=s.snapshot()
      routes.push({path,interrupted:sample.interrupted,actions,update:advice.update,
        inherited:detectFrameWindow(inside,frame(inside),ready,'inherited').update})
      s.close()
    }
  }
  return {baseline,marked,events,visible,initial:initial.update,reply,outcome,update:update.update,
    keys,writes,routes,timers,disposed}
})
