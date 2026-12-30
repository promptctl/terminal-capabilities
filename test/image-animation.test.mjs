import assert from 'node:assert/strict'
import test from 'node:test'
import {connectTerminal, createSession, createViewer, detectAnimation, detectGraphics, measureFrame} from 'terminal-capabilities'

const scope = {target:'preview',recipient:'host',generation:1}
const inline = 'image.kitty.inline'
const frames = 'image.kitty.frames'
const motion = 'image.kitty.animation'
const anchor = 'image.kitty.placeholders'
const compose = 'image.kitty.composition'
const pixel = (operation,result='observed')=>({operation,observer:'pixels',result})
const trial = [inline,'image.kitty.place',frames,motion,anchor,compose].map(op=>pixel(op))
const grant = operation=>({scope,operation,kind:'permission',source:'host',when:'before',value:'allow'})
const destination = observations=>({scope,output:{kind:'tty',columns:80,rows:24},
  observations:observations.map(grant)})
const geometry = {row:3,column:3,rows:2,columns:4}
const wire = measureFrame(Buffer.from('\x1b_Ga=T;AAAA\x1b\\'))
const candidate = {operation:inline,frames:[wire],receiverLimit:128}

test('animated steps are authorized only after the original Kitty tile is accepted',()=>{
  const connection = connectTerminal(destination([inline,frames,anchor]))
  const viewer = createViewer(connection)
  const p = viewer.plan({scope,trials:trial},[candidate],geometry)
  const advanced = detectAnimation(p,[frames,motion])
  assert.equal(advanced.action,'animate')
  assert.equal(advanced.current(),false)
  assert.equal(viewer.commit(p),true)
  assert.equal(advanced.current(),false)
  assert.equal(viewer.placed(p),true)
  assert.equal(advanced.current(),true)
  assert.equal(detectAnimation(p,[compose]).action,'advanced')
  assert.equal(detectAnimation(p,[]).action,'static')
  assert.equal(detectAnimation({...p},[motion]).action,'skip')
  assert.equal(detectAnimation(Object.create(p),[motion]).action,'skip')
  connection.invalidate('output')
  assert.equal(advanced.current(),false)
  assert.equal(detectAnimation(p,[motion]).action,'skip')
  viewer.close()
  connection.close()
})

test('one image ACK and one supported effect do not establish the other effects',()=>{
  const connection = connectTerminal(destination([inline,frames]))
  connection.declare({kind:'image',id:12,result:'ok',code:'OK'},{responder:0})
  const viewer = createViewer(connection)
  const observed = {scope,kittyQuery:12,trials:[...trial.slice(0,2),pixel(frames,'inconclusive'),pixel(motion)]}
  const plan = viewer.plan(observed,[candidate],geometry)
  const fallback = detectAnimation(plan,[frames,motion])
  assert.equal(fallback.action,'static')
  assert.equal(fallback.features[frames].support,'unknown')
  assert.equal(fallback.features[motion].support,'supported')
  assert.equal(fallback.features[compose].support,'unknown')
  viewer.close()
  connection.close()
})

test('preview requirements use the same grants and indexed placeholder route as refinement',()=>{
  for (const operation of [frames,anchor]) {
    const session = createSession(destination([inline]))
    const g = detectGraphics(session.snapshot(),{scope,trials:trial})
    assert.equal(g.check(operation).reasons[0].rule,'image.grant-required')
    assert.equal(g.plan([{operation:inline,largestFrame:10,limit:128,requires:[operation]}]).action.cause,'image.grant-required')
    session.close()
  }
  for (const key of ['colour','colour.indexed']) {
    const connection = connectTerminal({...destination([inline,frames,anchor]),formatter:{[key]:'strip'}})
    const viewer = createViewer(connection)
    const plan = viewer.plan({scope,trials:trial},[candidate],geometry)
    const result = detectAnimation(plan,[anchor])
    assert.equal(result.action,'static')
    assert.equal(result.features[anchor].reasons[0].rule,'image.placeholder-id-path')
    assert.equal(detectAnimation(plan,[frames,motion]).action,'animate')
    viewer.close()
    connection.close()
  }
})
