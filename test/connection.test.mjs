import assert from 'node:assert/strict'
import test from 'node:test'
import {capability, connectTerminal, createDispatcher, defaultsCapability, geometryCapability,
  inspectEndpoint, linkProviderCapability, modeCapability, readCapability, systemAppearanceCapability,
  watchLayout} from 'terminal-capabilities'

const scope = {target:'editor', recipient:'panel', generation:1}
const output = {kind:'browser',columns:80,rows:20}
const target = {output, path:'direct', scope}
const query = {kind:'mode', mode:2004}
const ready = {owned:true,paired:true,echo:false,paste:false,frameOpen:false,buffered:'empty',history:'ordered'}
const raw = {platform:'posix',direction:'input',handle:'keys',reader:'caller',display:'A',
  isTTY:true,foreground:true,termios:{canonical:false,signals:false,echo:false,vmin:1,vtime:0}}
const writer = inspectEndpoint({platform:'posix',direction:'output',handle:'tty',isTTY:true,display:'A'}).output
const measured = {...target, output:writer, inputs:[raw]}
function host(extra={}) {
  const sent=[], timers=new Set(), keys=[]
  const dispatcher = createDispatcher({
    now:()=>2,inspect:()=>ready,release:b=>keys.push(...b),
    write(q,begin,end){if(begin()){sent.push(q); end('sent')}return ()=>{}},
    schedule(deadline,fn){timers.add(fn);return ()=>timers.delete(fn)}, ...extra
  })
  return {dispatcher, sent, timers, keys}
}

test('one answer and an attachment agree on why a feature cannot be used',()=>{
  const fact = {operation:'hyperlink',scope,when:'before',source:'host',kind:'support',value:true}
  const no = {...fact,value:false}, deny = {...fact,kind:'permission',value:'deny'}
  for(const [observations,formatter,status] of [[[],{},'unknown'],[[fact],{},'available'],[[no],{},'unsupported'],
    [[fact,no],{},'conflict'],[[fact,deny],{},'denied'],[[fact],{hyperlink:'strip'},'unavailable-now']]){
    const at={...target,observations,formatter}
    const result=readCapability(at,capability('hyperlink'))
    assert.equal(result.status,status)
    assert.ok(result.reasons.length)
    const live=connectTerminal(at)
    assert.deepEqual(live.read(capability('hyperlink')),result)
    live.close()
  }
  assert.equal(readCapability(target,geometryCapability()).result.columns,80)
  assert.equal(readCapability(measured,capability('input.raw')).result.action.binding.index,0)
})

test('refuse a machine destination, incompatible pair, missing grant or incomplete acquisition before writing',async()=>{
  const h=host()
  for (const facts of [{output:{kind:'pipe'}},{role:'machine'},{overlap:'machine'},
    {inputs:[{...raw,display:'B'}]},{inputs:[{...raw,reader:'denied'}]},{inputs:[]},
    {inputs:[{...raw,change:'allow',termios:{...raw.termios,canonical:true}}]}]) {
    const c=connectTerminal({...measured,...facts},h)
    assert.equal((await c.probe(query)).outcome.kind,'skipped')
    c.close()
  }
  assert.deepEqual(h.sent,[])
  const c=connectTerminal(measured,h)
  assert.equal(h.timers.size,0)
  const pending=c.probe(query)
  assert.deepEqual(h.sent,[query])
  h.dispatcher.feed(Buffer.from('\x1b[?2004;2$y'))
  assert.equal((await pending).applied,true)
  assert.equal(c.read(modeCapability(2004)).result,'reset')
  c.close()
  h.dispatcher.close()
})

test('a deferred writer checks pairing again at commit and loses authority on revocation',async()=>{
  let commit, paired=true
  const h=host({inspect:()=>({...ready,paired}),write(q,start){commit=start;return ()=>{}}})
  const c=connectTerminal(measured,h)
  const late=c.probe(query)
  paired=false
  assert.equal(commit(),false)
  assert.equal((await late).outcome.kind,'skipped')
  paired=true
  const revoked=c.probe(query)
  c.update({...measured,observations:[{operation:'input.raw',kind:'permission',value:'deny',when:'before',scope,source:'host'}]})
  assert.equal(commit(),false)
  assert.equal((await revoked).applied,false)
  assert.equal(h.timers.size,0)
  c.close()
  h.dispatcher.close()
})

test('one dispatcher carries a shared reply across resize and cancellation, then late input across replacement',async()=>{
  const grid={...output}
  const layout=watchLayout(grid)
  const h=host({layout})
  const c=connectTerminal(target,h)
  const first=[],second=[],width=[]
  const cancel=c.subscribe(modeCapability(2004),v=>first.push(v.result))
  c.subscribe(modeCapability(2004),v=>second.push(v.result))
  c.subscribe(geometryCapability(),v=>width.push(v.result.columns))
  assert.equal(h.sent.length,0)
  const abort=new AbortController()
  const a=c.probe(query,{signal:abort.signal}),b=c.probe(query)
  grid.columns=92
  layout.refresh()
  h.dispatcher.feed(Buffer.from('\x1b[?20'))
  abort.abort()
  cancel()
  h.dispatcher.feed(Buffer.from('04;2$y'))
  assert.equal((await a).outcome.kind,'cancelled')
  assert.equal((await b).applied,true)
  assert.deepEqual(h.sent,[query])
  c.update({...target,formatter:{hyperlink:'strip'}})
  assert.deepEqual(first,[undefined])
  assert.deepEqual(second,[undefined,'reset'])
  assert.deepEqual(width,[80,92])
  const pending=c.probe({kind:'mode',mode:1004})
  c.suspend()
  c.resume({...target,scope:{...scope,generation:2}})
  h.dispatcher.feed(Buffer.from('z\x1b[?1004;1$y'))
  assert.equal((await pending).applied,false)
  assert.equal(c.read(modeCapability(1004)).result,undefined)
  assert.deepEqual(second,[undefined,'reset',undefined,undefined])
  assert.equal(Buffer.from(h.keys).toString(),'z\x1b[?1004;1$y')
  assert.equal(h.timers.size,0)
  c.close()
  assert.equal(layout.refresh(),true)
  h.dispatcher.feed(Buffer.from('p'))
  assert.equal(h.keys.at(-1),112)
  h.dispatcher.close()
  layout.close()
})

test('an accepted reply cannot cross an equal-size replacement, including before its continuation', async()=>{
  const h=host()
  const c=connectTerminal(target,h)
  const a=c.probe(query)
  h.dispatcher.feed(Buffer.from('\x1b[?2004;1$y'))
  c.update({...target,scope:{...scope,generation:2}})
  assert.equal((await a).applied,false)
  assert.equal(c.read(modeCapability(2004)).status,'unknown')
  c.declare({...query,status:'unrecognised'})
  assert.equal(c.read(modeCapability(2004)).status,'unsupported')
  c.invalidate({mode:2004})
  assert.equal(c.read(modeCapability(2004)).status,'unknown')
  c.close()
  h.dispatcher.close()
})

test('independent provider, appearance and formatter updates retain unrelated readings',()=>{
  const widget=hyperlink=>({...target,output:{endpoint:{handle:'panel',direction:'output',platform:'browser',
    handlers:{hyperlink},widget:{columns:30,rows:6}}}})
  const c=connectTerminal(widget('first'))
  const names=[],colours=[],themes=[],mode=[]
  c.subscribe(linkProviderCapability(),v=>names.push(v.result))
  c.subscribe(defaultsCapability(),v=>colours.push(v.status))
  const stop=c.subscribe(systemAppearanceCapability(),v=>themes.push(v.result))
  c.subscribe(modeCapability(2004),v=>mode.push(v.result))
  c.declare({...query,status:'reset'})
  c.update(widget('second'))
  c.update(widget('second'),'dark')
  stop()
  c.update({...widget('second'),formatter:{hyperlink:'strip'}},'light')
  assert.deepEqual(names,['first','second'])
  assert.deepEqual(themes,['unknown','dark'])
  assert.deepEqual(colours,['unknown'])
  assert.deepEqual(mode,[undefined,'reset'])
  c.close()
})

test('host subscriptions, reentrant delivery and cleanup are independent',()=>{
  const c=connectTerminal(target)
  const listeners=new Set()
  let name='a'
  const selector={subscribeFacts(fn){listeners.add(fn);return ()=>listeners.delete(fn)},
    select(){return {status:'available',result:name,reasons:[{rule:'host',evidence:[]}]}}}
  const first=[],second=[]
  const stop=c.subscribe(selector,v=>{first.push(v.result);if(v.result==='b'){name='c';listeners.values().next().value()}})
  c.subscribe(selector,v=>second.push(v.result))
  name='b'
  listeners.values().next().value()
  assert.deepEqual(first,['a','b','c'])
  assert.deepEqual(second,['a','c'])
  stop()
  stop()
  assert.equal(listeners.size,1)
  c.close()
  assert.equal(listeners.size,0)
  assert.throws(()=>c.subscribe(selector,()=>{}),/closed/)
})

test('a reader can lose its lease without changing which terminal is attached',async()=>{
  const h=host()
  const c=connectTerminal(measured,h)
  c.declare({...query,status:'set'})
  const pending=c.probe({kind:'keyboard'})
  c.update({...measured,inputs:[{...raw,reader:'denied'}]})
  assert.equal((await pending).applied,false)
  assert.equal(c.read(capability('input.raw')).status,'denied')
  assert.equal(c.read(modeCapability(2004)).result,'set')
  assert.equal(h.timers.size,0)
  c.close()
  h.dispatcher.close()
})

test('a borrowed grid belongs to its recipient and a passive dimension expires on invalidation',()=>{
  const live=watchLayout({endpoint:{platform:'browser',direction:'output',handle:'panel',widget:{columns:20,rows:5}}})
  const c=connectTerminal(target,{layout:live})
  assert.equal(c.read(geometryCapability()).result.columns,20)
  c.update({...target,scope:{...scope,generation:2,recipient:'other'}})
  assert.equal(c.read(geometryCapability()).status,'unknown')
  c.close()
  live.close()
  const single=connectTerminal(target)
  single.invalidate('resize')
  assert.equal(single.read(geometryCapability()).status,'unknown')
  single.close()
})

test('capture prototype policy and the actual writer once, including on refresh',async()=>{
  let reads=0
  class Target {
    get role(){return 'machine'}
    get output(){
      return {get endpoint(){
        return {platform:'browser',direction:'output',handle:String(++reads),widget:{columns:17,rows:8}}
      }}
    }
  }
  const h=host()
  const c=connectTerminal(new Target(),h)
  assert.equal(c.read(capability('text')).status,'unavailable-now')
  assert.equal((await c.probe(query)).outcome.reason,'sink.machine')
  assert.equal(c.current().geometry.recipient,'1')
  c.update(new Target())
  assert.equal(c.current().session.input.receiver.handle,'2')
  assert.equal(c.current().geometry.recipient,'2')
  assert.equal(reads,2)
  assert.deepEqual(h.sent,[])
  c.close()
  h.dispatcher.close()
})

test('a machine policy or cursor refusal on the same attachment revokes even a queued write',async()=>{
  let start
  const h=host({write(q,begin){start=begin;return ()=>{}}})
  const c=connectTerminal(target,h)
  const mode=c.probe(query)
  c.update({...target,role:'machine'})
  assert.equal(start(),false)
  assert.equal((await mode).outcome.kind,'retired')
  c.update(target)
  const cursor={kind:'cursor'}
  const before=c.probe(cursor)
  c.update({...target,observations:[{operation:'cursor.query',scope,when:'before',source:'host',kind:'permission',value:'deny'}]})
  assert.equal(start(),false)
  assert.equal((await before).outcome.kind,'retired')
  assert.equal((await c.probe(cursor)).outcome.reason,'permission.denied')
  const pipe={...raw,handle:'stdin',isTTY:false,transport:'pipe'}
  c.close()
  assert.equal(readCapability({...measured,inputs:[pipe,{...raw,reader:'denied'}]},capability('input.raw')).status,'denied')
  h.dispatcher.close()
})

test('only attributed replies refine a matching grid, and disagreement withdraws it',async()=>{
  const h=host()
  const c=connectTerminal({...target,output:{kind:'browser'}},h)
  const answer=geometryCapability()
  const seen=[]
  c.subscribe(answer,a=>seen.push([a.status,a.result.columns]))
  const cells={kind:'window',measure:'cells'}
  c.declare({...cells,width:60,height:24})
  assert.equal(c.read(answer).status,'unknown')
  const flight=c.probe(cells,{responder:0})
  h.dispatcher.feed(Buffer.from('\x1b[8;24;80t'))
  assert.equal((await flight).applied,true)
  assert.deepEqual(seen.at(-1),['available',80])
  c.update(target)
  c.declare({...cells,width:90,height:20},{responder:0})
  assert.deepEqual(seen.at(-1),['conflict',undefined])
  c.invalidate('resize')
  assert.deepEqual(seen.at(-1),['unknown',undefined])
  c.declare({...cells,width:96,height:20},{responder:0})
  assert.deepEqual(seen.at(-1),['available',96])
  c.close()
  h.dispatcher.close()
})

test('selection cannot send past a nested update, cancellation or close',()=>{
  const c=connectTerminal(target)
  const mode=modeCapability(2004)
  const sent=[]
  c.subscribe({select(view){
    const a=mode.select(view)
    if(a.result==='set')c.declare({...query,status:'reset'})
    return a
  }},v=>sent.push(v.result))
  c.declare({...query,status:'set'})
  assert.deepEqual(sent,[undefined,'reset'])
  const stop=c.subscribe({...mode,equal(){stop();return false}},a=>sent.push(a.result))
  c.invalidate({mode:2004})
  assert.deepEqual(sent,[undefined,'reset','reset',undefined])
  c.subscribe({select(view){c.close();return mode.select(view)}},()=>assert.fail('sent after close'))
})

test('a retiring writer can install another attachment without inheriting the interrupted update',async()=>{
  const next=(generation,columns)=>({...target,output:{...output,columns},scope:{...scope,generation}})
  const observed=[]
  const h=host({write(q,start,end){
    if(start())end('sent')
    return ()=>{
      const view=c.current()
      observed.push([view.session.generation,view.geometry.columns,view.systemAppearance])
      c.update(next(3,120),'light')
    }
  }})
  const c=connectTerminal(target,h)
  const result=c.probe({kind:'keyboard'})
  c.update(next(2,40),'dark')
  assert.equal((await result).applied,false)
  assert.deepEqual(observed,[[2,40,'dark']])
  const view=c.current()
  assert.deepEqual([view.session.generation,view.geometry.columns,view.systemAppearance],[3,120,'light'])
  c.close()
  h.dispatcher.close()
})
