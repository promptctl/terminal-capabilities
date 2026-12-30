import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, planPreview, planClipboard, tmuxClipboard, clipboardOutcome, matchReply} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'display', recipient: 'pane', generation: 2}
const claim = operation => ({scope, operation, source: 'host', when: 'before', kind: 'support', value: true})
const grant = operation => ({...claim(operation), kind: 'permission', value: 'allow'})
const view = (ops, extra = {}) => capture({scope, output: {kind: 'tty'},
  observations: ops.map(o => typeof o === 'string' ? claim(o) : o), ...extra})
const sixel = {operation: 'image.sixel', largestFrame: 94, limit: 128}
const inline = {operation: 'image.kitty.inline', largestFrame: 307, limit: 512}

test('E72 · DA1 alone cannot choose Sixel or scrolling at a margin', () => {
  const [working, disabled, filtered, fixed] = record('evidence/E72.json').trials
  assert.deepEqual(working.replies, filtered.replies)
  assert.equal(working.strings[0].length, sixel.largestFrame)
  assert.equal(filtered.accepted, 0)
  assert.equal(disabled.options.sixelSupport, false)
  assert.equal(fixed.options.sixelScrolling, false)
  const ops = [sixel.operation,grant(sixel.operation)]
  const ask = input => planPreview(input,[sixel]).action
  assert.equal(ask(view(['image'])).kind, 'text')
  assert.equal(ask(view([sixel.operation])).cause, 'image.grant-required')
  assert.equal(ask(view(ops)).kind, 'preview')
  assert.equal(ask(view(ops,{path:{blockedAt:0}})).kind, 'text')
  assert.equal(ask(view([...ops,{...claim(sixel.operation),value:false}])).kind, 'text')
  assert.equal(ask(view(ops,{role:'machine'})).kind, 'skip')
  const scroll = [{...sixel,scrolling:true}]
  assert.equal(planPreview(view(ops),scroll).action.kind,'text')
  assert.equal(planPreview(view([...ops,'image.sixel.scroll']),scroll).action.kind,'preview')
})

test('E35 · file visibility at the SSH receiver and advanced placement are separate', () => {
  const arms = record('foundations/images/E35a.json').runs.ssh.child.arms
  function answer(arm) {
    const frame = Buffer.from(arm.replies,'hex')
    return matchReply({kind:'image',id:73},frame.subarray(0,frame.indexOf('\x1b\\')+2))
  }
  assert.deepEqual(arms.map(arm => answer(arm).reply.code), ['OK','OK','EBADF'])
  const file = {...inline,operation:'image.kitty.file',resolved:false}
  const options = [file,inline,sixel]
  const ops = [file.operation,grant(file.operation),inline.operation,grant(inline.operation),'image.kitty.place']
  const input = view(ops)
  const result = planPreview(input,options)
  assert.equal(result.action.index,1)
  assert.equal(result.choices[0].failure,'image.unresolved-medium')
  assert.equal(planPreview(input,[{...file,resolved:true}]).action.kind,'preview')
  for (const op of ['image.kitty.delete','image.kitty.frames','image.kitty.animation','image.kitty.composition','image.kitty.placeholders']) {
    const request = [{...inline,requires:[op]}]
    assert.equal(planPreview(input,request).action.kind,'text')
    assert.equal(planPreview(view([...ops,op,grant(op)]),request).action.kind,'preview')
  }
})

test('E73d · match the image ID separately from a later cursor reply, scrolling and deletion', () => {
  const {normal, quiet} = record('evidence/E73d.json').runs.direct.child
  for (const variant of [normal,quiet]) {
    const raw = Buffer.from(variant.placed.reply, 'hex')
    const split = raw.indexOf('\x1b[')
    assert.equal(matchReply({kind:'image',id:73},raw.subarray(split)).kind,'unclaimed')
    if (variant === normal) {
      assert.equal(matchReply({kind:'image',id:73},raw.subarray(0,split)).reply.result,'ok')
      assert.equal(matchReply({kind:'image',id:72},raw.subarray(0,split)).kind,'unclaimed')
    } else assert.equal(split,0)
    for (const observer of ['quartz','kitty']) {
      assert.equal(variant.placed[observer].box[1] - variant.scrolled[observer].box[1],35)
      assert.equal(variant.deleted[observer].pixels,0)
    }
  }
})

test('E74 · complete string limit and multipart reception both matter', () => {
  const [cell,pixel,oversize,parts,joined,download] = record('evidence/E74.json').trials
  assert.equal(download.downloads,1)
  assert.deepEqual(parts.strings,joined.strings)
  assert.deepEqual(cell.strings,oversize.strings)
  const single = {operation:'image.iterm.single',largestFrame:cell.strings[0].length,limit:128,sizing:'cells'}
  const shorter = {...single,operation:'image.iterm.multipart', largestFrame:Math.max(...parts.strings.map(s=>s.length))}
  const ops = [single.operation,grant(single.operation),'image.iterm.cells']
  assert.equal(planPreview(view(ops),[single,shorter]).action.kind,'text')
  const input = view([...ops,shorter.operation,grant(shorter.operation),sixel.operation,grant(sixel.operation)])
  assert.equal(planPreview(input,[single,shorter,sixel]).action.index,1)
  const pixels = {...single,largestFrame:pixel.strings[0].length,limit:512,sizing:'pixels'}
  assert.equal(planPreview(input,[pixels,sixel]).action.index,1)
  assert.throws(() => planPreview(input,[{...single, operation:'image.iterm.download'}]),TypeError)
})

test('E75 · private tmux application copy, forced server copy and opaque forwarding', () => {
  const operation = 'clipboard.52.clipboard.write'
  for (const t of record('evidence/E75.json').trials) {
    if (t.origin === 'tmux') {
      assert.equal(t.changed,t.ms)
      continue
    }
    const opaque = t.wrap ? {forward:{kind:'tmux',setting:t.wrap,visible:true,limit:128},envelopeBytes:42} : undefined
    const route = tmuxClipboard(t.setting,t.ms,opaque)
    const path = {end:'display',hops:[{kind:'layer', handles:{[operation]:route}}]}
    const input = view([operation,{...grant(operation),value:t.grant?'allow':'deny'}],{path})
    const plan = planClipboard(input,{direction:'write',protocol:52,selection:'clipboard',bytes:t.length,limit:16})
    assert.equal(plan.action.kind === 'use',t.changed)
    assert.equal(plan.check.delivery.steps[0].kind,route)
  }
  const forward = {kind:'tmux',setting:'on',visible:true,limit:41}
  assert.equal(tmuxClipboard('off',false,{forward,envelopeBytes:42}),'blocked')
  assert.equal(tmuxClipboard('on','unknown'),'unknown')
})

test('E32 and E76 · independent grants, empty result, missing reply and cancellation', () => {
  const rows = record('foundations/clipboard/E32.json').results
  assert.equal(rows.filter(r=>r.operation==='write' && r.provider==='updated').length,3)
  assert.equal(clipboardOutcome('empty-frame'),'ambiguous')
  assert.equal(clipboardOutcome('silence'),'unknown')
  assert.equal(clipboardOutcome('unrelated'),'pass-through')
  assert.equal(clipboardOutcome('DONE'),'acknowledged')
  for (const row of record('evidence/E76.json').trials) {
    const {protocol, target: selection, operation: direction, condition} = row
    const op = 'clipboard.'+protocol+'.'+selection+'.'+direction
    const input = view([op,grant(op)])
    const request = {protocol,selection,direction,bytes:row.payload,limit:16,channel:row.route}
    const decision = planClipboard(input,request)
    assert.equal(decision.action.kind, ['unpaired','over'].includes(condition) ? 'skip' : 'use')
    if (row.statuses[0] === 'EPERM') assert.equal(clipboardOutcome(row.statuses[0]),'denied')
    if (row.late) assert.equal(clipboardOutcome('cancelled'),'retired')
    const other = direction === 'write' ? 'read' : 'write'
    assert.equal(planClipboard(input,{...request,direction:other,bytes:1}).action.kind,'skip')
    assert.equal(planClipboard(view([op]),request).action.kind,'skip')
    assert.equal(planClipboard(input,{...request,selection:selection==='primary'?'clipboard':'primary'}).action.kind,'skip')
    assert.equal(JSON.stringify(planClipboard(input,{...request,data:'SYNTHETIC'})).includes('SYNTHETIC'),false)
  }
})
