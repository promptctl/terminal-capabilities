import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {capability, connectTerminal, createDispatcher, modeCapability, queryBytes, watchAudience} from 'terminal-capabilities'
import {observe} from './membership-observer.mjs'

const [prior,,features] = JSON.parse(readFileSync(0,'utf8'))
const url = 'https://example.org/study'
const link = Buffer.from('\x1b[H\x1b[2J[\x1b]8;;' + url + '\x07there\x1b]8;;\x07]END')
const plain = Buffer.from('\x1b[H\x1b[2J[there]END ' + url)
const query = {kind:'mode',mode:2004}
const ready = {owned:true,paired:true,paste:false,echo:false,frameOpen:false,buffered:'empty',history:'ordered'}
function channel(initial) {
  const sent=[], returned=[], retired=[], timers=new Set()
  let seat=initial
  const dispatcher=createDispatcher({now:()=>11,inspect:()=>ready,
    schedule(_at,fn){timers.add(fn);return ()=>timers.delete(fn)},
    write(q,begin,end){
      const owner=seat
      if(begin()){sent.push(queryBytes(q));end('sent')}
      return ()=>retired.push({owner,when:seat})
    },
    release(bytes,event){returned.push([seat,Buffer.from(bytes).toString('hex'),event ?? null])}
  })
  return {dispatcher,sent,returned,retired,timers,replace(next){seat=next}}
}

const response = await observe(process.env.TC_D93_DISPLAY, async receiver => {
  const aHost=channel('A'), bHost=channel('B')
  const A=await receiver(), B=await receiver()
  const term='xterm.js'
  const display={build:{product:term,version:prior.engine}}
  const output={kind:'browser',columns:80,rows:24}
  const a=connectTerminal({output},aHost), b=connectTerminal({output},bHost)
  const [bare] = features.rows
  const layer={kind:'tmux',limit:4096,client:{term: 'xterm-256color',version:features.version,binary:features.binary,
    features:prior.trials.at(-1).members.B.features,request:'default',visible:true,allowPassthrough:bare.before.option}}
  const member=(connection,recipient,generation,layers=[])=>({scope:{target:'renderer',recipient,generation},connection,
    recipient:{destination:{writer:{output},display,layers},channel:'paired'}})
  const choice = {operation:'hyperlink',payload:link,reply:'none'}
  const first=member(a,'first',1), old=member(b,'old',1,[layer]), successor=member(b,'next',2)
  const watch=watchAudience({members:[first,old],complete:true})
  const seenA=[], seenB=[], decisions=[]
  const stop=watch.subscribe(()=>decisions.push(watch.choose(choice).action))
  a.declare({...query,status:'reset'})
  b.declare({kind:'keyboard',flags:5})
  b.declare({kind:'window',measure:'cells',width:80,height:24})
  const stopA=a.subscribe(modeCapability(2004), answer=>seenA.push(answer.result))
  const stopB=b.subscribe(capability('hyperlink'), answer=>seenB.push(answer.result.action.kind))
  const aID=a.current().session.attachmentId
  const state=()=>({generation:b.current().session.generation,cells:[b.current().geometry.columns,b.current().geometry.rows],
    keyboard:b.current().session.read({kind:'keyboard'})?.reply.flags ?? null,
    screen:b.current().session.read({kind:'window',measure:'cells'})?.reply.width ?? null,
    link:b.read(capability('hyperlink')).result.action.kind})
  const beforeState=state()
  async function draw(widgets) {
    const {action}=watch.choose(choice)
    if (action.kind!=='common') throw Error('Expected measured common representation')
    const bytes=action.encoding==='native'?link:plain
    return {action,receivers:await Promise.all(widgets.map(widget=>widget.sample(bytes)))}
  }
  const before=await draw([A,B])
  const writers = [first,old].map((entry, privateWriter)=>({...entry,recipient:{...entry.recipient,privateWriter}}))
  watch.update({members:writers,complete:true})
  const selected=watch.choose(choice).action
  if(selected.kind!=='private') throw Error('Expected distinct writers')
  const privateOutput={action:selected,receivers:await Promise.all(selected.writes.map(write=>
    [A,B][write.index].sample(write.encoding==='native'?link:plain)))}
  watch.update({members:[first],complete:false})
  const missing=watch.choose(choice).reasons[0].rule
  const retained=b.current().session.status
  watch.update({members:[old,first],complete:true})
  const pending=b.probe(query)
  const asked=bHost.sent.at(-1)
  const oldReply=await B.send(asked)
  const C=await receiver()
  bHost.replace('C')
  watch.update({members:[first,successor],complete:true})
  const closedOld=await B.close()
  const input=Buffer.from('z\x1b[200~NEXT\x1b[201~')
  bHost.dispatcher.feed(Buffer.concat([Buffer.from(oldReply.reply),input]))
  const outcome=await pending
  const afterState=state()
  const after=await draw([A,C])
  watch.update({members:[first,member(b,'next',3,[layer])],complete:true})
  const settings = {action:watch.choose(choice).action, generation:b.current().session.generation}
  watch.update({members:[first],complete:true})
  const detached=b.current().session.status
  watch.update({members:[first,member(b,'next',4)],complete:true})
  const reconnected={state:b.current().session.status, generation:b.current().session.generation}
  const unaffected={identity:aID===a.current().session.attachmentId, seen:seenA, reply:a.current().session.read(query)?.reply.status}
  stop();stopA();stopB();watch.close()
  a.close();b.close()
  aHost.dispatcher.close();bHost.dispatcher.close()
  return {before,after,privateOutput,beforeState,afterState,missing,retained,query:Buffer.from(asked).toString('hex'),
    observed:oldReply,expired:{applied:outcome.applied,outcome:outcome.outcome.kind},
    successor:bHost.returned, retired:bHost.retired, afterWrites:bHost.sent.length, timers:[aHost.timers.size,bHost.timers.size],
    unaffected, seenB, decisions, settings, detached,reconnected,
    cleanup:[await A.close(), closedOld, await C.close()]}
})

const observer = createHash('sha256').update(readFileSync(new URL('./membership-observer.mjs',import.meta.url))).digest('hex')
console.log(JSON.stringify({...response,observer}))
