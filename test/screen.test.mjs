import test from 'node:test'
import assert from 'node:assert/strict'
import {capture, detectScreen} from 'terminal-capabilities'

const values = {cup: 'template', cub1: 'left', el: 'line', smcup: 'enter', rmcup: 'exit', civis: 'hide',
  cnorm: 'show', sc: 'save', rc: 'restore', u7: 'position'}
const terminfo = {term: 'example', status: 'found', origin: 'host', values}
const state = {cursor: 'visible', buffer: 'main', saved: 'free'}
const detect = (extra = {}, initial = state) => detectScreen(capture({output: {isTTY: true}, terminfo, ...extra}), initial)

test('declarations are inert and independent across directions, erase extents and pairs', () => {
  const view = detect()
  assert.equal(view.absolute.usable, true)
  assert.equal(view.relative.left.selected, 'cub1')
  assert.equal(view.relative.right.usable, false)
  assert.equal(view.line.usable, true)
  assert.equal(view.display.usable, false)
  assert.equal(view.position.query.usable, true)
  assert.equal(view.position.reply.status, 'unqueried')
  for (const pair of [view.save, view.hide, view.alternate]) assert.ok(pair.usable && pair.restore.usable)
  const inherited = detect({}, {buffer: 'alternate', cursor: 'hidden', saved: 'occupied'})
  for (const pair of [inherited.save, inherited.hide, inherited.alternate]) assert.equal(pair.reason, 'initial.enabled')
  assert.equal(detect({}, {}).hide.reason, 'initial.unknown')
  const changed = detect({terminfo: {...terminfo, corrections: {rmcup: {status: 'cancelled'}, rc: '', cnorm: 1}}})
  for (const pair of [changed.save, changed.hide, changed.alternate]) assert.equal(pair.reason, 'restore.unavailable')
  assert.equal(changed.alternate.restore.entries[0].corrected, true)
  assert.equal(detect({env: {TERM: 'other'}}).line.reason, 'terminfo.mismatch')
})

test('selected writer, recovery path, policy and state contradictions override candidates', () => {
  for (const extra of [{role: 'machine'}, {role: 'pager'}, {output: {kind: 'pipe'}}, {path: 'unknown'},
    {formatter: {'screen.main': 'strip'}}]) assert.equal(detect(extra).alternate.usable, false)
  const scope = {target: 'stdout', recipient: 'app', generation: 0}
  const claim = {scope, when: 'before', source: 'measurement'}
  const view = detect({scope, observations: [
    {...claim, operation: 'cursor.hide', kind: 'state', value: 'enabled'},
    {...claim, operation: 'cursor.absolute', kind: 'support', value: false},
    {...claim, operation: 'screen.main', kind: 'permission', value: 'deny'}]})
  assert.equal(view.absolute.usable, false)
  assert.equal(view.hide.reason, 'initial.conflict')
  assert.equal(view.alternate.reason, 'restore.unavailable')
})

test('an alternate screen can itself overwrite the parent cursor save slot', () => {
  const onlySwitch = {terminfo: {...terminfo, values: {smcup: 'enter', rmcup: 'exit'}}}
  assert.equal(detect(onlySwitch, {buffer: 'main'}).alternate.reason, 'save.unknown')
  assert.equal(detect(onlySwitch).alternate.usable, true)
  assert.equal(detect(onlySwitch, {...state, saved: 'occupied'}).alternate.reason, 'save.enabled')
  const scope = {target: 'stdout', recipient: 'parent', generation: 2}
  const observations = [{operation: 'cursor.save', scope, source: 'host', when: 'before', kind: 'state', value: 'enabled'}]
  assert.equal(detect({scope, observations}).alternate.reason, 'save.conflict')
})

test('a local cursor response belongs to the answering layer', () => {
  const pane = {kind: 'layer', handles: {'cursor.query': 'answered'}}
  const {query} = detect({path: {hops: [pane], end: 'display'}}).position
  assert.equal(query.usable, true)
  assert.equal(query.evidence.delivery.outcome, 'answered')
  assert.equal(query.evidence.delivery.at, 0)
  assert.equal(detect({path: {hops: [{kind: 'unknown'}, pane], end: 'display'}}).position.query.usable, false)
})
