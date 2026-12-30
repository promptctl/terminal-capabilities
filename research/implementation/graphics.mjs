import {readFileSync} from 'node:fs'
import {createSession, detectGraphics, parseReply} from 'terminal-capabilities'

const [sixel, kitty, inline] = JSON.parse(readFileSync(0, 'utf8'))
const scope = {target:'diagnostic-writer', recipient:'fixture-display', generation:1}
const report = value => value ? parseReply(Buffer.from(value)) : undefined
function fixture(run, trial, transfer, path) {
  const options = trial.options
  const widget={addon:'@xterm/addon-image', version:run.addon, bundle:run.addon_sha256,
    sixel:options.sixelSupport ? 'enabled' : 'disabled', sixelScrolling:options.sixelScrolling,
    inline:options.iipSupport ? 'enabled' : 'disabled'}
  const target={scope, output:{kind:'browser'}, build:{product:'xterm.js',version:run.engine}, path,
    observations:[{scope,source:'host',kind:'permission',when:'before',operation:transfer,value:'allow'}]}
  const session=createSession(target)
  const da1=report(trial.replies[0])
  if (da1) session.declare(da1,{responder:path==='direct'?0:path.hops.length})
  return {session,widget}
}
const glyph='image.sixel'
const sixels=sixel.trials.map(trial=>{
  const path=trial.name==='filter'?{hops:[{kind:'layer',handles:{[glyph]:'blocked','image.sixel.scroll':'blocked'}}],end:'display'}:'direct'
  const {session,widget}=fixture(sixel,trial,glyph,path)
  const graphics=detectGraphics(session.snapshot(),{scope,widget})
  const preview={operation:glyph,largestFrame:Buffer.byteLength(trial.strings[0]),limit:128}
  return {name:trial.name,advertised:graphics.evidence.sixel,path:graphics.check(glyph).delivery.outcome,
    placement:graphics.plan([preview]).action, scroll:graphics.plan([{...preview,scrolling:true}]).action}
})
const runs=kitty.runs.direct.child
const measured = JSON.parse(process.env.TC_GRAPHICS_RASTER)
function studyKitty(name, trial) {
  const operation='image.kitty.inline'
  const session=createSession({scope,output:{kind:'tty'},observations:[
    {scope,operation,kind:'permission',source:'host',when:'before',value:'allow'}]})
  const reply=Buffer.from(trial.query.reply,'hex')
  const delimiter=reply.indexOf('\x1b\\')
  if (delimiter>=0) session.declare(parseReply(reply.subarray(0,delimiter+2)),{responder:0})
  const history=measured[name] ?? {}
  const result=(state, expected)=>state===expected?'observed':state==='absent'?'missing':'inconclusive'
  const initial=result(history.placed,'placed')
  const trials=[
    {operation,observer:'pixels',result:initial},
    {operation:'image.kitty.place',observer:'pixels',result:initial},
    {operation:'image.kitty.scroll',observer:'pixels',result:initial==='observed' ? result(history.scrolled,'scrolled') : 'inconclusive'},
    {operation:'image.kitty.delete',observer:'pixels',result:history.scrolled==='scrolled' && history.deleted==='absent' ? 'observed' : 'inconclusive'}
  ]
  const view=session.snapshot()
  const graphics=detectGraphics(view,{scope,trials,kittyQuery:72})
  const replyOnly=detectGraphics(view,{scope,kittyQuery:72})
  const wrong=detectGraphics(view,{scope,kittyQuery:73})
  const candidate={operation,largestFrame:Buffer.from(trial.placed.sent,'hex').length,limit:512}
  return {name,correct:graphics.evidence.kitty ?? null, foreign:wrong.evidence.kitty ?? null,
    replyOnly:replyOnly.plan([candidate]).action, preview:graphics.plan([candidate]).action,
    scroll:graphics.check('image.kitty.scroll').usable, removed:graphics.check('image.kitty.delete').usable,
    animation:graphics.check('image.kitty.animation').support}
}
const kittens=['normal','quiet'].map(name=>studyKitty(name,runs[name]))
const parts=inline.trials.filter(t=>['cell','pixel','native-parts','joined','oversize'].includes(t.name)).map(trial=>{
  const multipart=trial.strings.length>1
  const transfer='image.iterm.'+(multipart?'multipart':'single')
  const {session,widget}=fixture(inline,trial,transfer,'direct')
  const assembled=multipart && trial.join && trial.delivered.length===1 && trial.delivered[0]===inline.trials[0].strings[0]
  const trials=assembled?[{operation:transfer,observer:'assembler',result:'observed'}]:[]
  const g=detectGraphics(session.snapshot(),{scope,widget,trials})
  return {name:trial.name, assembly:g.check('image.iterm.multipart').support, plan:g.plan([{
    operation:transfer,largestFrame:Math.max(...trial.strings.map(s=>Buffer.byteLength(s))),
    sizing:trial.name==='pixel'?'pixels':'cells',limit:trial.limit??512
  }]).action}
})
console.log(JSON.stringify({sixels,kittens,parts}))
