import assert from 'node:assert/strict'
import test from 'node:test'
import {snapshot, createSession, planFrame, watchLayout, detectGeometry} from 'terminal-capabilities'
import {draw, diagnostic} from '../examples/renderer.mjs'

const output = {isTTY:true, columns:16, rows:6}
const build = {product:'xterm.js', version:'6.0.0'}
const terminfo = {term:'fixture', origin:'host', status:'found', values:{
  cup:'move', el:'line', ed:'display', csr:'margins', dl1:'delete', ri:'reverse',
  sc:'save', rc:'restore', smcup:'enter', rmcup:'exit'}}
const state = {buffer:'main', saved:'free', origin:'screen', margins:{top:1,bottom:6}, pendingWrap:false, autoWrap:true}
const base = {output, motion:'always', terminfo, build}
const provider = {name:'width', version:'1', measure:s => [...s].length + Number(s.includes('中'))}
function host() {
  let columns = 16
  const layout = watchLayout(() => detectGeometry({...output,columns}), () => ({
    context:{id:'panel',font:'A',providers:[provider]}, samples:[{text:'中',cells:2}],
    renderer:{grid:{id:'panel',columns,rows:6},font:'A',samples:[{text:'✓',decoded:'✓',resolvedGlyphs:[9]}]}}))
  const writer = {sink:'terminal', state, view:snapshot(base), layout}
  return {writer, resize(n) { columns = n; layout.refresh() }}
}
const machine = {sink:'report', view:snapshot({output, role:'machine'})}
test('a complete row includes the measured symbol and the visible address', () => {
  const {writer,resize} = host()
  const frame = planFrame([machine,writer], diagnostic)
  assert.equal(frame.index,1)
  assert.equal(frame.text,'✓ 中Ω https://a')
  assert.equal(frame.width.cells,15)
  assert.equal(frame.action.kind,'partial')
  assert.equal(frame.action.paint,5)
  assert.equal(frame.span.link.kind,'use')
  assert.deepEqual(frame.marks.open,['bold'])
  assert.equal(frame.theme.variant,'neutral')
  resize(15)
  assert.equal(planFrame([writer],diagnostic).action.reason,'width.edge')
  resize(16)
  assert.equal(frame.current(),false)
  assert.equal(planFrame([writer],{...diagnostic,mode:'full'}).action.kind,'full')
  const plain = {...writer, view:snapshot({...base, glyph:'ascii', formatter:{'margins.reset':'strip'}})}
  const result = planFrame([plain],diagnostic)
  assert.equal(result.action.kind,'append')
  assert.equal(result.action.reason,'formatter.strip')
  assert.equal(result.prefix,'! ')
  writer.layout.close()
  assert.equal(planFrame([writer],diagnostic).kind,'decline')
})

test('sink aliases, retired sessions and stale recipients cannot acquire a display', () => {
  const {writer} = host()
  assert.equal(planFrame([{...writer,sink:'report'},machine],diagnostic).kind,'decline')
  const s = createSession(base)
  s.suspend()
  assert.equal(planFrame([{...writer,view:s.snapshot()}],diagnostic).kind,'decline')
  const scope = {target:'stderr',recipient:'elsewhere',generation:1}
  const other = planFrame([{...writer,view:snapshot({...base,scope})}],diagnostic)
  assert.equal(other.action.reason,'recipient.changed')
  assert.equal(other.prefix,'! ')
  const missing = planFrame([{view:snapshot(base)}],diagnostic)
  assert.equal(missing.action.reason,'width.unknown')
  assert.equal(missing.prefix,'! ')
  assert.equal(planFrame([{...writer,view:snapshot({...base,motion:'never'})}],diagnostic).action.reason,'motion.disabled')
  writer.layout.close()
})

test('the host retains one layout, unwinds on resize and releases a failed full frame', async () => {
  const {writer,resize} = host()
  const log = []
  const {painted} = await draw([writer],diagnostic,(_,bytes,step) => {
    log.push(step)
    if (step === 'enter') resize(22)
  })
  assert.equal(painted,false)
  assert.deepEqual(log,['enter','leave'])
  const full = []
  await assert.rejects(draw([writer],{...diagnostic,mode:'full'},(_,bytes,step) => {
    full.push(step)
    if (step === 'paint') throw Error('aborted')
  }),/aborted/)
  assert.deepEqual(full,['enter','paint','leave'])
  writer.layout.close()
})

test('theme follows the selected session and its invalidations without taking input', () => {
  const s = createSession(base)
  const frame = () => planFrame([{view:s.snapshot(), surface:{responder:0}}], diagnostic)
  s.inject({kind:'colour',selector:11,rgb:['ffff','ffff','ffff']},{responder:0})
  assert.equal(frame().theme.variant,'light')
  s.invalidate('theme')
  assert.equal(frame().theme.variant,'neutral')
  s.close()
})

test('a refused acquisition owns no cleanup and a changed width provider retires delayed paint', async () => {
  const {writer} = host()
  const steps = []
  try {
    await assert.rejects(draw([writer],diagnostic,async (_,bytes,step) => {
      steps.push(step)
      if (step === 'enter') throw Error('not accepted')
    }), /not accepted/)
    assert.deepEqual(steps, ['enter'])
    steps.length = 0
    await draw([writer],diagnostic,(_,bytes,step) => {
      steps.push(step)
      if (step === 'enter') provider.version = '2'
    })
    assert.deepEqual(steps,['enter','leave'])
  } finally {
    provider.version = '1'
    writer.layout.close()
  }
})

test('layout text observations still challenge a same-scope measurement', () => {
  const scope = {target:'stderr',recipient:'editor',generation:1}
  const view = snapshot({...base,scope})
  const text = snapshot({...base,scope,observations:[{scope,operation:'text.glyph',sample:'✓',
    kind:'support',when:'before',source:'host',value:false}]}).input
  const layout = watchLayout(output, () => ({text,renderer:{grid:{id:'editor',columns:16,rows:6},
    font:'A',samples:[{text:'✓',decoded:'✓',resolvedGlyphs:[9]}]}}))
  const frame = planFrame([{view,layout}], diagnostic)
  assert.equal(frame.glyph.glyph.support,'conflict')
  assert.equal(frame.prefix,'! ')
  const next = snapshot({...base, scope:{...scope,generation:2}})
  assert.equal(planFrame([{view:next,layout}],diagnostic).glyph.glyph.support,'unknown')
  layout.close()
})

test('the encoder uses the selected foreground, even with basic stripped', async () => {
  const view = snapshot({...base,depth:'rgb',formatter:{'colour.basic':'strip'}})
  let emitted
  await draw([{view}], {...diagnostic,span:{ownsStyle:true}}, (_,bytes) => { emitted = bytes })
  assert.ok(emitted.includes('\x1b[38;2;0;255;255m'))
  assert.ok(!emitted.includes('\x1b[36m'))
})
