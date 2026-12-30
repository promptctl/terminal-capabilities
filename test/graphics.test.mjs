import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, detectGraphics, parseReply} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope={target:'preview',recipient:'widget',generation:1}
const source=record('evidence/E72.json')
const build={product:'xterm.js',version:source.engine}
const widget={addon:'@xterm/addon-image',version:source.addon,bundle:source.addon_sha256,sixel:'enabled',sixelScrolling:true}
const operation='image.sixel'
const grant={scope,operation,source:'host',when:'before',kind:'permission',value:'allow'}
const target={scope,output:{kind:'browser'},build,observations:[grant]}
const tile={operation,largestFrame:94,limit:128}
const pixel=(operation,result='observed')=>({operation,observer:'pixels',result})

test('the same DA1 feature is a hint on clear and filtered paths',()=>{
  const reply=parseReply(Buffer.from(source.trials[0].replies[0]))
  for(const blocked of [false,true]){
    const session=createSession(blocked?{...target,path:{hops:[{kind:'layer',handles:{[operation]:'blocked'}}],end:'display'}}:target)
    session.declare(reply,{responder:blocked?1:0})
    const detected=detectGraphics(session.snapshot(),{scope,widget})
    assert.equal(detected.evidence.sixel,true)
    assert.equal(detected.plan([tile]).action.kind,blocked?'text':'preview')
    assert.equal(detectGraphics(session.snapshot(),{scope}).check(operation).support,'unknown')
    assert.equal(detectGraphics(session.snapshot(),{scope,widget:{...widget,version:'0.9.1'}}).check(operation).support,'unknown')
    session.close()
  }
})

test('attributed replies survive writer-only reports but do not supply placement',()=>{
  const session=createSession(target)
  const at={responder:0}
  session.declare({kind:'attributes',codes:[4,1]},at)
  session.declare({kind:'attributes',codes:[62,4,22]})
  session.declare({kind:'image',id:72,result:'ok',code:'OK'},at)
  session.declare({kind:'image',id:72,result:'error',code:'ENOENT'})
  const view=session.snapshot()
  assert.deepEqual(view.readUnbound({kind:'attributes'}).reply.codes,[62,4,22])
  assert.equal(view.readUnbound({kind:'image',id:72}).reply.code,'ENOENT')
  const valid=detectGraphics(view,{scope,kittyQuery:72,handlers:['image.kitty.place']})
  assert.equal(valid.evidence.sixel,false)
  assert.equal(valid.evidence.kitty.result,'ok')
  assert.deepEqual(valid.evidence.registered,['image.kitty.place'])
  assert.equal(valid.check('image.kitty.place').support,'unknown')
  assert.equal(detectGraphics(view,{scope,kittyQuery:73}).evidence.kitty,undefined)
  assert.equal(detectGraphics(view,{scope, trials:[{operation:'image.kitty.place',observer:'decoder',result:'observed'}]})
    .check('image.kitty.place').support,'unknown')
  session.close()
})

test('the same permission and scope apply to independent placement and transfer evidence',()=>{
  const never=createSession({...target,observations:[]})
  const valid=createSession(target)
  const trial=[pixel(operation)]
  assert.equal(detectGraphics(never.snapshot(),{scope,trials:trial}).check(operation).reasons[0].rule,'image.grant-required')
  const g=detectGraphics(valid.snapshot(),{scope,trials:trial})
  assert.equal(g.plan([tile]).action.kind,'preview')
  const conflict=detectGraphics(valid.snapshot(),{scope,trials:[...trial,pixel(operation,'missing')]})
  assert.equal(conflict.check(operation).support,'conflict')
  assert.equal(conflict.plan([tile]).action.kind,'text')
  assert.equal(detectGraphics(valid.snapshot(),{scope:{...scope,generation:2},trials:trial}).plan([tile]).action.cause,'image.stale-scope')
  valid.suspend()
  assert.equal(detectGraphics(valid.snapshot(),{scope,trials:trial}).plan([tile]).action.kind,'skip')
  valid.close();never.close()
})

test('host assembly needs a viable decoder and native multipart paint is independent',()=>{
  const transport='image.iterm.multipart'
  const option={operation:transport,sizing:'cells',largestFrame:81,limit:128}
  const session=createSession({...target,observations:[{...grant,operation:transport}]})
  const facts={scope,widget:{...widget,inline:'enabled'}}
  const joined={operation:transport, observer:'assembler', result:'observed'}
  const missing={operation:'image.iterm.single',observer:'decoder',result:'missing'}
  const plan=trials=>detectGraphics(session.snapshot(),{...facts,trials}).plan([option])
  assert.equal(plan([joined]).action.kind,'preview')
  assert.equal(plan([joined,missing]).action.kind,'text')
  assert.equal(plan([missing,pixel(transport)]).action.kind,'preview')
  session.close()
})
