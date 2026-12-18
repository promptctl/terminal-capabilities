import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const scope = {target:'renderer', recipient:'view', generation:1}
const palette = {operation:'palette.set',scope,ownership:'exclusive',index:67}
const title = {operation:'title.set',scope,ownership:'exclusive'}
const cursor = {operation:'cursor.colour',scope,ownership:'exclusive',
  saved:{operation:'cursor.colour',scope,value:'original-ink'}}
const q = {kind:'palette',index:67}
const rgb = ['f','AB','0123']
const output = {kind:'tty'}
const input = {scope,output,observations:[
  ...['palette.set','palette.push','palette.pop','title.set','title.push','title.pop','cursor.colour']
    .map(operation => ({scope,operation,kind:'support',source:'measurement',value:true,when:'before'})),
  {scope,operation:'palette.set',kind:'permission',value:'allow',source:'host',when:'before'}]}

function confirm(change, kind, result = 'written') {
  const write = change.next()
  assert.equal(write.kind, kind)
  assert.equal(change.next(), undefined)
  assert.equal(write.report(result), true)
  assert.equal(write.report('written'), false)
  return write
}

test('a confirmed push is already owned before set or after a refused set', () => {
  const a = createSession(input).appearance
  for (const interrupt of ['after push','during push','failed set','held']) {
    const change = a.acquire(title)
    const push = change.next()
    if (interrupt === 'during push') change.release()
    assert.equal(push.report('written'),true)
    if (interrupt === 'failed set') confirm(change,'set','not-written')
    if (interrupt === 'held') confirm(change,'set')
    change.release()
    confirm(change,'pop')
    change.release()
    assert.equal(change.status(),'released')
    assert.equal(change.next(),undefined)
  }
  assert.deepEqual(a.handoff(),[])
})

test('the owned original survives invalidation of cached and in-flight palette readings', async () => {
  const h = fixture(true)
  const s = createSession(input,h.coordinator)
  s.declare({...q,rgb},{responder:0})
  const change = s.appearance.acquire(palette)
  const pending = s.probe(q,{responder:0})
  confirm(change,'set')
  assert.equal((await pending).applied,false)
  assert.equal(s.snapshot().read(q),undefined)
  s.invalidate({palette:68})
  change.release()
  const write = confirm(change,'restore')
  assert.deepEqual(write.original,{scope,index:67,rgb})
  assert.ok(Object.isFrozen(write.original.rgb))
  h.clean()
})

test('stack reservation covers every index and a competing sibling prevents pop', () => {
  const s = createSession(input)
  const stack = s.appearance.acquire(palette)
  confirm(stack,'push')
  confirm(stack,'set')
  const other = {...palette,index:68}
  s.declare({kind:'palette',index:68,rgb},{responder:0})
  assert.equal(s.appearance.acquire(other).cause,'appearance.busy')
  s.invalidate({palette:68})
  stack.release()
  assert.equal(stack.next(),undefined)
  assert.equal(s.appearance.handoff()[0].outstanding,'pop')
  assert.equal(s.appearance.acquire(palette).cause,'appearance.unresolved')
})

test('a newer shell title cannot be overwritten and a failed restore remains visible', () => {
  const a = createSession(input).appearance
  const one = a.acquire(title), two = a.acquire(cursor)
  confirm(one,'push')
  confirm(one,'set')
  confirm(two,'set')
  one.changed('superseded')
  one.release()
  assert.equal(one.next(),undefined)
  two.release()
  confirm(two,'restore','not-written')
  two.release()
  assert.equal(two.next(),undefined)
  assert.deepEqual(a.handoff().map(({subject,reason,outstanding}) => [subject.operation,reason,outstanding]),
    [['title.set','superseded','pop'],['cursor.colour','failed','restore']])
})

test('inherited and unsupported effects never become owned, unknown acquisition never authorizes cleanup', () => {
  const a = createSession(input).appearance
  for (const request of [{...title,ownership:'inherited'},{...title,ownership:'unknown'},
    {...title,scope:{...scope,generation:0}}, {...cursor,operation:'cursor.shape'}]) {
    assert.equal(a.acquire(request).kind,'skip')
  }
  const declined = a.acquire(cursor)
  confirm(declined,'set','not-written')
  declined.release()
  assert.equal(declined.next(),undefined)
  const change = a.acquire(title)
  confirm(change,'push','unknown')
  change.release()
  assert.equal(change.next(),undefined)
  assert.equal(a.handoff()[0].reason,'uncertain')
  const blocked = createSession({...input,formatter:{'title.pop':'strip'}})
  assert.equal(blocked.appearance.acquire(title).kind,'skip')
})

test('losing the attachment retires an issued instruction even at the same generation', () => {
  for (const transition of ['suspend','replace','close','detach']) {
    const s = createSession(input)
    const change = s.appearance.acquire(title)
    confirm(change,'push')
    const write = change.next()
    if (transition === 'replace') s.attach({output,scope:{...scope,generation:2}})
    else s[transition]()
    s.resume()
    assert.equal(write.report('written'),false)
    assert.equal(change.next(),undefined)
    assert.equal(s.appearance.handoff()[0].scope.generation,1)
    assert.equal(s.appearance.handoff()[0].reason,'uncertain')
  }
})

test('a reentrant getter cannot plan from an expired original', () => {
  const s = createSession(input)
  s.declare({...q,rgb},{responder:0})
  const request = {...palette,get trial() { s.invalidate('theme') }}
  assert.equal(s.appearance.acquire(request).cause,'appearance.stale')
})

test('a successor can resolve a specific repair, including an empty saved title', () => {
  const a = createSession(input).appearance
  const request = {...title,saved:{scope,operation:'title.set',value:''}}
  const first = a.acquire(request)
  confirm(first,'set')
  first.release()
  assert.equal(confirm(first,'restore','not-written').savedValue,'')
  const second = a.acquire(cursor)
  confirm(second,'set','unknown')
  const [failed,other] = a.handoff()
  assert.equal(failed.savedValue,'')
  assert.equal(a.resolved({...failed}),false)
  assert.equal(a.acquire(request).cause,'appearance.unresolved')
  assert.equal(a.resolved(failed),true)
  assert.deepEqual(a.handoff(),[other])
  const again = a.acquire(request)
  confirm(again,'set','unknown')
  assert.equal(a.resolved(failed),false)
  assert.equal(a.acquire(request).cause,'appearance.unresolved')
})

test('resolving a palette save expires readings taken before the host repair', () => {
  const s = createSession(input)
  const change = s.appearance.acquire(palette)
  confirm(change,'push')
  change.changed('superseded')
  s.declare({...q,index:68,rgb},{responder:0})
  assert.equal(s.appearance.resolved(s.appearance.handoff()[0]),true)
  assert.equal(s.snapshot().read({...q,index:68}),undefined)
})

test('missing decoration value cannot authorize set unless a paired stack can recover', () => {
  const a = createSession(input).appearance
  const absent = a.acquire({...cursor,saved:{scope,operation:'cursor.colour'}})
  assert.equal(absent.kind,'skip')
  const stack = a.acquire({...title,saved:{scope,operation:'title.set'}})
  confirm(stack,'push')
  stack.release()
  confirm(stack,'pop')
})
