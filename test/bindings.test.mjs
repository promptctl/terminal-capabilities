import test from 'node:test'
import assert from 'node:assert/strict'
import {detectKeyboard} from 'terminal-capabilities'

const scope = {provider:'test', version:'1', route:'direct', screen:'alternate', attachmentGeneration:'a', protocolGeneration:'1'}
const press = {key:'c', modifiers:['ctrl'], phase:'press'}
const release = {...press, phase:'release'}
const bytes = Buffer.from('\x1b[99;5u\x1b[99;5:3u')
const sample = {scope, source:'synthetic', stimulus:press, bytes, callbacks:[press,release]}
const choose = (...trials) => detectKeyboard(scope, trials).choose

test('require the requested phase, wire form and modifier in the same trial', () => {
  const keys = choose(sample)
  assert.equal(keys(press).selection.encoding, 'csi-u')
  assert.equal(keys(release).selection.encoding, 'kitty-events')
  assert.equal(keys({...press,phase:'repeat'}).action, 'skip')
  const missed = {...sample, callbacks:[press,{...release,modifiers:[]}]}
  assert.equal(choose(missed)(release).selection.outcome, 'wire-only')
  assert.equal(choose(missed,sample)(release).selection.outcome,'conflicted')
  assert.equal(choose({...sample, bytes:Buffer.from('\x1b[27;5;99~')})(press).selection.encoding,'modifyOtherKeys')
  assert.equal(choose({...sample,bytes:Buffer.from('\x1b[200~\x03\x1b[201~')})(press).action,'skip')
})

test('an old generation or injected event cannot verify delivery', () => {
  const old = {...scope,protocolGeneration:'0'}
  assert.equal(choose({...sample,source:'injected'},{...sample,scope:old})(press).action,'skip')
  const report = {scope:old,result:{kind:'timeout', key:'keyboard',possibleLateReply:true}}
  assert.equal(detectKeyboard(scope,[],report).report,undefined)
  assert.equal(choose({...sample,source:'physical'})(press).selection.source,'physical')
})

test('legacy collisions and two ordinary presses cannot certify a binding', () => {
  const trial = (key, modifiers, bytes) => {
    const stimulus = {key,modifiers,phase:'press'}
    return {...sample,bytes:Buffer.from(bytes),stimulus,callbacks:[stimulus]}
  }
  const tab = trial('Tab',[],'\t')
  assert.equal(choose(tab)(tab.stimulus).action,'ambiguous')
  const digit = trial('1',[],'1')
  assert.equal(choose(digit,trial('1',['shift'],'1'))(digit.stimulus).action,'ambiguous')
  assert.equal(choose(trial('a',[],'aa'))({key:'a',phase:'repeat',modifiers:[]}).action,'skip')
})

test('snapshots retain neither byte buffers nor mutable callbacks', () => {
  const trial = {...sample,bytes:Buffer.from(bytes),callbacks:[{...release}]}
  const read = choose(trial)
  trial.bytes.fill(0)
  trial.callbacks.length = 0
  assert.equal(read(release).action,'bind')
  assert.throws(()=>read({...press,modifiers:['unknown']}),TypeError)
})

test('the host can erase a distinction the terminal preserved', () => {
  const tab = {key:'Tab',modifiers:[],phase:'press'}
  const first = {...sample,stimulus:tab,bytes:Buffer.from('\x1b[9u'),callbacks:[tab]}
  const other = {...first,stimulus:{...press,key:'i'},bytes:Buffer.from('\x1b[105;5u')}
  assert.equal(choose(first)(tab).action,'bind')
  assert.equal(choose(first,other)(tab).action,'ambiguous')
})

test('only a hold can contradict observed repeat', () => {
  const repeat = {...press, phase:'repeat'}
  const held = {...sample,bytes:Buffer.from('\x1b[99;5:2u'),callbacks:[repeat]}
  assert.equal(choose(held,sample)(repeat).action,'bind')
  assert.equal(choose(held,{...sample,held:true})(repeat).selection.outcome,'conflicted')
})
