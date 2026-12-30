import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, detectGraphics, measureFrame, selectTransfer} from 'terminal-capabilities'

const scope = {target:'tile', recipient:'display', generation:1}
const operation = 'image.kitty.inline'
const place = 'image.kitty.place'
const file = 'image.kitty.file'
const frames = ['\x1b_Ga=T,m=1;AAAA\x1b\\','\x1b_Gm=0;AAAA\x1b\\'].map(s => measureFrame(Buffer.from(s)))
const candidate = {operation, frames, receiverLimit:128}
const trial = operation => ({operation, observer:'pixels', result:'observed'})
const grant = (operation,value='allow') => ({scope, operation, value, kind:'permission', source:'host', when:'before'})
function graphics(input = {}) {
  const session = createSession({scope, output:{kind:'browser'}, observations:[grant(operation),grant(file)], ...input})
  return {session, detected:detectGraphics(session.snapshot(), {scope,trials:[trial(operation),trial(place),trial(file)]})}
}

test('the measured Kitty continuation and its placement share the packet path', () => {
  const limit = frames[0].bytes + frames[0].escapes + 9
  const hop = {kind:'layer',handles:{[operation]:'wrapped', text:'native'},
    forward:{kind:'tmux',limit,setting:'on',visible:true}}
  for (const delta of [0,1]) {
    const {session, detected} = graphics({path:{end:'display',hops:[{...hop,forward:{...hop.forward,limit:limit-delta}}]}})
    const result = selectTransfer(detected.input,detected,[candidate])
    assert.equal(result.plan.action.kind,delta ? 'text' : 'preview')
    assert.deepEqual(result.candidates[0].recipe,[{at:0,kind:'tmux'}])
    assert.equal(result.candidates[0].frames.length,2)
    assert.throws(() => detected.plan([{operation,largestFrame:1,limit:128,framing:[]}]), /Empty image framing/)
    session.close()
  }
})

test('namespace and each permission remain independent and preserve original indices', () => {
  const reference = {...candidate,operation:file,frames:[frames[0]],namespace:'shared',grant:'allow'}
  const choices = [{...reference,namespace:'local-only'},{...reference,grant:'deny'},reference,candidate]
  for (const fail of [false,true]) {
    const {session,detected} = graphics(fail ? {observations:[grant(operation),grant(file,'deny')]} : {})
    const result = selectTransfer(detected.input, detected, choices)
    assert.equal(result.plan.action.index, fail ? 3 : 2)
    assert.deepEqual(result.plan.choices.slice(0,2).map(c=>c.failure),
      fail ? ['permission.denied','permission.denied'] : ['image.unresolved-medium','image.reference-grant-required'])
    const sameScope = createSession({scope,output:{kind:'browser'}})
    assert.equal(selectTransfer(sameScope.snapshot().input,detected,choices).plan.action.cause,'image.stale-capture')
    session.close()
    sameScope.close()
  }
})
