import {readFileSync} from 'node:fs'
import {PassThrough} from 'node:stream'
import {connectTerminal,createViewer,detectAnimation,measureFrame} from 'terminal-capabilities'

const [record] = JSON.parse(readFileSync(0))
const witnessed = JSON.parse(process.env.TC_ANIMATION_WITNESS)
const native = record.runs.direct.child
const scope = {target:'viewer',recipient:'proof',generation:1}
const inline = 'image.kitty.inline'
const frames = 'image.kitty.frames'
const play = 'image.kitty.animation'
const compose = 'image.kitty.composition'
const anchor = 'image.kitty.placeholders'
const place = 'image.kitty.place'
const kitty = [frames,play,compose,anchor]
const sample = step => {
  const issued = Buffer.from(step.sent,'hex').toString('latin1')
  return Buffer.from(issued.slice(0,issued.indexOf('\x1b7\x1b[15;1H')),'latin1')
}
const base = sample(native.loop.base)
const payloads = {
  [frames]:[sample(native.loop.added)],
  [play]:[sample(native.loop.running),sample(native.loop.composition_before)],
  [compose]:[sample(native.loop.pinned_second),sample(native.loop.composed)],
  [anchor]:[sample(native.placeholder.anchored)],
}
const effect = (operation,result='observed') => ({operation,observer:'pixels',result})
const active = [effect(inline),effect(place),...[
  [frames,'frames'],[play,'animation'],[compose,'composition'],[anchor,'placeholders'],
].map(([op,observed])=>effect(op,witnessed[observed]?'observed':'inconclusive'))]
const target = (scope,path,role,skipGrant) => ({scope,path,role,
  output:role === 'machine' ? {kind:'pipe'} : {kind:'tty',columns:80,rows:24},
  observations:[inline,frames,anchor].filter(op=>op!==skipGrant)
    .map(operation=>({scope,operation,kind:'permission',source:'host',value:'allow',when:'before'})),
})

function exercise(name,required,{trials=active,path='direct',role,skipGrant,retire}={}) {
  const connection = connectTerminal(target(scope,path,role,skipGrant))
  if (typeof path === 'object') connection.declare({kind:'window',measure:'cells',width:80,height:24},{responder:path.hops.length})
  const viewer = createViewer(connection)
  function plan(wire,columns) {
    const candidate = {operation:inline,frames:[measureFrame(wire.subarray(wire.indexOf('\x1b_G')))],receiverLimit:4096}
    return viewer.plan({scope,trials},[candidate],{row:4,column:5,rows:2,columns})
  }
  let baseWire = base
  let basePlan = plan(baseWire,4)
  if (required.includes(anchor) && detectAnimation(basePlan,required).action === 'advanced') {
    baseWire = sample(native.placeholder.virtual_only)
    basePlan = plan(baseWire,2)
  }
  const tested = retire === 'copy' ? {...basePlan} : basePlan
  if (retire === 'attach') connection.update(target({...scope,recipient:'next',generation:2},path,role,skipGrant))
  const decision = detectAnimation(tested,required)
  const readyBefore = decision.current()
  const received = []
  const sink = new PassThrough()
  sink.on('data', bytes=>received.push(bytes.toString('hex')))
  let accepted = false
  if (['animate','advanced','static'].includes(decision.action) && viewer.commit(basePlan)) {
    sink.write(baseWire)
    accepted = viewer.placed(basePlan)
  }
  const readyAfter = decision.current()
  if (['animate','advanced'].includes(decision.action) && readyAfter) {
    for (const operation of required) {
      const commands = payloads[operation]
      for (const command of commands) {
        if (!decision.current()) throw Error('advanced operation expired')
        sink.write(command)
      }
    }
  }
  if (decision.action === 'text' && readyAfter) sink.write('[preview unavailable]')
  sink.end()
  const choices = decision.features && Object.fromEntries(kitty.map(op=>[op,decision.features[op].support]))
  viewer.close()
  connection.close()
  return {name,action:decision.action,reason:decision.reasons[0].rule,choices,
    readyBefore,readyAfter,accepted,received,readyAfterClose:decision.current()}
}

const refused = {end:'display',hops:[{kind:'layer',imageLimit:4096,
  handles:{[inline]:'native',[place]:'native',[frames]:'native',[play]:'native',[compose]:'blocked',text:'native'}}]}
const playback = [frames,play]
console.log(JSON.stringify([
  exercise('playback',playback),
  exercise('composition',[frames,compose]),
  exercise('placeholder',[anchor]),
  exercise('static-only',playback,{trials:active.slice(0,2)}),
  exercise('lost-frame',playback,{trials:active.map(t=>t.operation===frames?effect(frames,'inconclusive'):t)}),
  exercise('composition-filtered',[...playback,compose],{path:refused}),
  exercise('frame-grant-absent',playback,{skipGrant:frames}),
  exercise('placeholder-grant-absent',[anchor],{skipGrant:anchor}),
  exercise('no-motion',[]),
  exercise('unknown',playback,{trials:[]}),
  exercise('machine',playback,{role:'machine'}),
  exercise('replacement',playback,{retire:'attach'}),
  exercise('copy',playback,{retire:'copy'}),
]))
