import assert from 'node:assert/strict'
import test from 'node:test'
import {snapshot, planAttributes, planSpan, catalogue} from 'terminal-capabilities'

const output = {kind: 'tty'}
const build = {product: 'xterm.js', version: '6.0.0'}
const target = {output, build, env: {NO_COLOR: '1'}}
const direct = snapshot(target)
const marks = ['bold', 'faint', 'italic', 'inverse', 'strike', 'overline']

test('M03.6 • shared cleanup reapplies the outer intensity and deduplicates 22', () => {
  const plan = planAttributes(direct, ['bold', 'faint', 'italic', 'faint'], ['bold'])
  assert.deepEqual(plan.open, ['faint', 'italic'])
  assert.deepEqual(plan.close, ['italic.reset', 'intensity.reset', 'bold'])
  assert.deepEqual(planAttributes(direct, ['faint', 'bold'], []).close, ['intensity.reset'])
  assert.deepEqual(planAttributes(direct, ['bold'], ['faint']).close, ['intensity.reset', 'faint'])
  assert.deepEqual(planAttributes(direct, marks, []).open, marks)
  assert.equal(planAttributes(direct, marks).omitted.length, 6)
  assert.equal(planSpan(direct).link.kind, 'use')
  assert.equal(direct.check('underline.colour').action.kind, 'fallback')
  assert.equal(direct.check('underline.curly').action.kind, 'use')
})

test('a delivered onset does not imply a usable selective reset or restoration', () => {
  const id = direct.check('strike.reset').inference.rules[0].id
  const withdrawn = snapshot(target, catalogue(undefined, [{rule: id}]))
  const action = planAttributes(withdrawn, ['strike', 'italic'], [])
  assert.deepEqual(action.open, ['italic'])
  assert.equal(action.omitted[0].reason, 'strike.reset.unavailable')
  const stripped = snapshot({...target, formatter: {bold: 'strip'}})
  assert.equal(planAttributes(stripped, ['faint'], ['bold']).omitted[0].reason, 'outer.unrestorable')
  assert.deepEqual(planAttributes(snapshot({output}), marks, []).open, [])
  assert.deepEqual(planAttributes(snapshot({...target, output: {kind:'pipe'}}), marks, []).open, [])
  assert.equal(planAttributes(snapshot({...target, role: 'machine'}), marks, []).kind, 'reroute')
})

test('an exact terminal entry offers only the operations its templates encode', () => {
  const terminfo = {term: 'local', origin: 'host', status: 'found',
    values: {sitm:'\x1b[3m', ritm:'\\E[23m', bold:'\x1b[1m', smxx:'\x1b[9m', rmxx:'\x1b[0m'}}
  const view = snapshot({output, terminfo, env: {TERM:'local'}})
  assert.deepEqual(planAttributes(view, marks, []).open, ['italic'])
  assert.equal(view.check('bold').support, 'supported')
  assert.equal(view.check('strike.reset').support, 'unknown')
  assert.equal(snapshot({output, terminfo, env:{TERM:'other'}}).check('italic').support, 'unknown')
})

test('E147 • the same endpoint receives inverse in place of italic through Screen', () => {
  const screen = snapshot({...target, path: {hops: [{kind:'screen', profile:'E04', version:'4.00.03'}], end:'display'}})
  assert.equal(screen.explain('italic').delivery.outcome, 'transformed')
  assert.deepEqual(planAttributes(screen, marks, []).open, ['bold','faint','inverse'])
  const tmux = snapshot({...target, path: {hops: [{kind:'tmux', profile:'E04', version:'3.8a',
    usstyle:false, hyperlinks:true}], end:'display'}})
  assert.deepEqual(planAttributes(tmux, marks, []).open, marks.slice(0, 5))
  const unknown = snapshot({...target, build: {...build, version:'6.0.1'}})
  assert.deepEqual(planAttributes(unknown, marks, []).open, [])
})
