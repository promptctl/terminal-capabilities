import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, snapshot, tracePath} from 'terminal-capabilities'
import {record} from './records.mjs'

const target = {output: {kind: 'tty'}, build: {product: 'alacritty', version: '0.11.0'}}
const display = (...hops) => ({end: 'display', hops})
const tmux = {kind: 'tmux', version: '3.8a', profile: 'E04', hyperlinks: true, usstyle: true}
const screen = {kind: 'screen', version: '4.00.03', profile: 'E04'}
const gap = {kind: 'unknown'}
const link = 'hyperlink'

test('E04/E08 • feature declarations predict separate cell effects and callbacks', () => {
  const frames = record('evidence/E04.json').frames
  const clicks = record('evidence/E08.json').rows
  assert.equal(frames.length, 6)
  for (const [index, {host, features, frame_hex}] of frames.entries()) {
    const path = host === 'direct' ? 'direct' : host === 'screen' ? display(screen)
      : display({...tmux, hyperlinks: features.includes('hyperlinks'), usstyle: features.includes('usstyle')})
    const view = snapshot({...target, path})
    const {delivery, advice} = view.explain(link)
    assert.equal(advice, view.check(link))
    assert.equal(delivery, view.explain(link).delivery)
    const preserved = delivery.outcome === 'delivered'
    assert.equal(advice.action.kind === 'use', preserved)
    const kitty = record('evidence/E39.json').frames[index]
    assert.equal(kitty.text, 'PUC[there]END')
    assert.deepEqual(kitty.uri, [...Array(4).fill(null),
      ...Array(5).fill(preserved ? 'https://example.org' : null), ...Array(4).fill(null)])
    const row = clicks[index]
    assert.equal(row.path, [host, features].filter(Boolean).join(' '))
    assert.equal(row.text, 'PUC[there]END')
    assert.deepEqual(row.activations, [[], ...Array(5).fill(preserved ? ['https://example.org'] : []), []])
    if (host === 'tmux' && preserved) {
      assert.match(Buffer.from(frame_hex, 'hex').toString(), /\x1b\]8;id=tmux\d+;https:\/\/example.org/)
      assert.equal(delivery.steps[0].effect, 'rewritten-id')
      assert.deepEqual(advice.action.route.map(s => s.at), [0, 1])
    }
    const style = tracePath(view.input, 'underline.curly')
    assert.equal(style.outcome, ['delivered', 'blocked', 'blocked', 'delivered', 'delivered', 'transformed'][index])
    assert.equal(kitty.inverse[2], style.outcome === 'transformed')
    assert.equal(kitty.underline[2], {delivered: 3, transformed: 1, blocked: 0}[style.outcome])
    if (host === 'screen') assert.equal(style.steps[0].effect, 'single-underline-and-inverse')
    assert.deepEqual(style.alternatives.map(a => a.outcome), ['delivered', 'delivered'])
  }
})

test('partial paths retain later barriers without placing an unobserved responder', () => {
  const at = (path, op = link) => tracePath(capture({...target, path}), op)
  assert.equal(at('direct').outcome, 'delivered')
  assert.equal(at({hops: [tmux], end: 'unknown'}).at, 1)
  assert.equal(at(display({...screen, version: '5.0'}), 'underline.curly').outcome, 'unknown')
  assert.equal(at(display({...tmux, version: '3.4'})).outcome, 'unknown')
  const path = display(gap, screen, tmux)
  const missing = snapshot({...target, path, links: 'always'}).explain(link)
  assert.equal(missing.advice.action.cause, 'path.blocked')
  assert.equal(missing.delivery.at, 1)
  assert.deepEqual(missing.delivery.steps.map(s => s.kind), ['unknown', 'blocked'])
  const unknown = at(display(gap, {kind: 'layer', handles: {'cursor.query': 'answered'}}), 'cursor.query')
  assert.equal(unknown.outcome, 'unknown')
  assert.equal(unknown.at, 0)
  assert.throws(() => at(display({kind: 'display'}, tmux)), /Invalid hop/)
  assert.throws(() => at(display({kind: 'layer', handles: {hyperlink: 'answered'}})))
})

test('F20 • only the escaped operation stops at the logger', () => {
  const view = snapshot({...target, path: display(tmux), formatter: {hyperlink: 'escape'}})
  const {delivery, advice} = view.explain(link)
  assert.equal(delivery.at, 'formatter')
  assert.deepEqual(delivery.steps, [])
  assert.equal(advice.action.cause, 'formatter.escape')
  assert.equal(delivery.alternatives[0].outcome, 'delivered')
  assert.equal(tracePath(view.input, 'underline.curly').outcome, 'delivered')
})

test('F32/F39/F40 • one pane can answer, consume and forward separate operations', () => {
  const cases = record('foundations/transport/E27b.json').cases
  const pane = cases.tmux
  assert.equal(pane.writer.stages[0].received.map(([, hex]) => hex).join(''), '1b5b333b3752')
  const outer = pane.frames[0].events.flatMap(e => e.replies)
  assert.ok(outer.length && !outer.includes('1b5b333b3752'))
  const mark = record('foundations/shell/E34b.json').runs['explicit-pane'].child.stages[2]
  assert.ok(mark.shell.includes('D;7'))
  assert.equal(mark.pane_status, '7')
  assert.deepEqual(mark.host, [])
  const image = record('foundations/images/E35b.json').runs.tmux.child.arms[0]
  assert.equal(Buffer.from(image.replies, 'hex').toString(), '\x1b[8;1R\x1b_Gi=73;OK\x1b\\')
  const handles = {'cursor.query': 'answered', 'prompt.mark': 'consumed', image: 'wrapped'}
  const input = capture({...target, path: display({kind: 'layer', handles})})
  handles.image = 'blocked'
  for (const [op, outcome, at] of [['cursor.query', 'answered', 0], ['prompt.mark', 'consumed', 0],
    ['image', 'delivered', 1], [link, 'unknown', 0]]) {
    const trace = tracePath(input, op)
    assert.equal(trace.outcome, outcome)
    assert.equal(trace.at, at)
    assert.ok(Object.isFrozen(trace.steps[0]))
  }
  assert.equal(tracePath(input, 'image').steps[0].kind, 'wrapped')
})

test('a missing tail is visible on force and a known text barrier requires rerouting', () => {
  const forced = snapshot({...target, links: 'always', path: {end: 'unknown', hops: [tmux]}})
  assert.deepEqual(forced.check(link).action.route, [{at: 0, kind: 'native'}, {at: 1, kind: 'unknown'}])
  const path = display({kind: 'layer', handles: {hyperlink: 'blocked', text: 'blocked'}})
  assert.equal(snapshot({...target, path}).check(link).action.text, 'reroute')
})
