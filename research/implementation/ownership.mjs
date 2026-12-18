import {readFileSync} from 'node:fs'
import {createSession, parseReply} from 'terminal-capabilities'

const [old,live,titles,cursors] = JSON.parse(readFileSync(0,'utf8'))
const cases = []
const scope = {target:'child',generation:1,recipient:'direct'}
const steps = live.runs.direct.child.steps
const sample = key => parseReply(Buffer.from(steps[key].reply,'hex')).rgb
const trial = {scope,index:67,responder:0,baseline:sample('custom'),requested:['abab','cdcd','efef'],
  changed:sample('changed'),popped:sample('popped'),preview:sample('preview'),recovered:sample('recovered')}
const title = titles.cases[0].rows
const cursor = cursors.cases[0].rows
const support = (operation,value) => ({scope,operation,value,when:'before',source:'measurement',kind:'support'})
const observations = [
  {scope,operation:'palette.set',source:'host',when:'before',kind:'permission',value:'allow'},
  support('title.set',title[2].window === 'preview'),
  ...['title.push','title.pop'].map(op => support(op,title[4].window === title[0].window &&
    title[4].window !== title[3].window)),
  support('cursor.colour',cursor[1].pixels !== cursor[2].pixels)]
const palette = {operation:'palette.set',index:67,trial}
const caption = {operation:'title.set'}
const colour = {operation:'cursor.colour',saved:{operation:'cursor.colour',scope,value:'#ff3030'}}

// [LAW:effects-at-boundaries] This caller owns the encoders and a simulated receiver.
function run(request, arm, original, preview, encode) {
  const session = createSession({scope,output:{kind:'tty'},observations})
  const {appearance} = session
  const stack = [], log = []
  let value = original
  const {operation} = request
  if (operation === 'palette.set') {
    const bytes = Buffer.from(old.runs.direct.child.steps.custom.reply,'hex')
    session.inject(parseReply(bytes), {responder:0})
  }
  const ownership = arm === 'inherited' ? 'inherited' : 'exclusive'
  const change = appearance.acquire({...request,scope,ownership})
  function dispatch(step) {
    const next = step.kind === 'restore' ? step.original?.rgb.join('/') ?? step.savedValue : preview
    const bytes = step.kind === 'push' ? '\x1b[22;2t' : step.kind === 'pop' ? '\x1b[23;2t' : encode(next)
    const refused = arm === 'failed' && step.kind === 'restore' || arm === 'declined' && step.kind === 'set'
    if (!refused) {
      if (step.kind === 'push') stack.push(value)
      else if (step.kind === 'pop') value = stack.pop()
      else value = next
    }
    const result = refused ? 'not-written' : 'written'
    log.push({kind:step.kind,bytes:refused ? '' : bytes,result,value})
    if (!step.report(result)) throw Error('unmatched report')
  }
  if (change.kind === 'change') {
    try {
      let step
      while ((step = change.next())) {
        dispatch(step)
        if (arm === 'partial' || arm === 'declined' && step.kind === 'set') break
      }
      if (arm === 'parent' || arm === 'same' || arm === 'unknown') {
        if (arm === 'parent') value = operation === 'title.set' ? title[3].window : '4444/5555/6666'
        log.push({kind:arm === 'unknown' ? 'lost' : 'parent',value})
        change.changed(arm === 'unknown' ? 'uncertain' : 'superseded')
      }
      throw new Error('interrupted')
    } catch (error) {
      if (error.message !== 'interrupted') throw error
    } finally {
      change.release()
      let step
      while ((step = change.next())) dispatch(step)
    }
  }
  cases.push({operation,arm,original,preview,log,value,stack,handoff:appearance.handoff(),
    status:change.kind === 'change' ? change.status() : change.cause})
  session.close()
}

for (const arm of ['owned','parent','same','unknown','failed','inherited']) {
  run(palette,arm,sample('custom').join('/'),sample('changed').join('/'),v => '\x1b]4;67;rgb:'+v+'\x1b\\')
}
for (const arm of ['owned','partial','declined','parent']) {
  run(caption,arm,title[0].window,title[2].window,v => '\x1b]2;'+v+'\x07')
}
run(colour,'owned','#ff3030','#3060ff',v => '\x1b]12;'+v+'\x07')
run({operation:'cursor.shape'},'inherited','2','6',v => '\x1b['+v+' q')
console.log(JSON.stringify(cases))
