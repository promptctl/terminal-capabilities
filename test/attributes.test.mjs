import assert from 'node:assert/strict'
import test from 'node:test'
import {check, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const output = {kind: 'tty'}
const scope = {target: 'stdout', generation: 4, recipient: 'display'}
const claim = (operation, value = true, kind = 'support') => ({scope, operation,
  when: 'before', source: 'measurement', kind, value})
const target = (observations, extra = {}) => ({output, scope, observations, ...extra})
const tmux = usstyle => ({kind: 'tmux', version: '3.8a', profile: 'E04', hyperlinks: false, usstyle})

test('Every text attribute and each underline reset reads only its own scoped claim', () => {
  const view = snapshot(target([
    claim('bold'), claim('italic', false), claim('underline.double'),
    claim('underline.colour.reset', false), claim('underline.reset')
  ]))
  assert.equal(view.check('bold').action.kind, 'use')
  assert.equal(view.check('italic').support, 'unsupported')
  assert.equal(view.check('underline.double').action.kind, 'use')
  assert.equal(view.check('underline.colour').support, 'unknown')
  assert.equal(view.check('underline.colour.reset').support, 'unsupported')
  assert.equal(view.check('underline.reset').action.kind, 'use')
})

test('Fancy underline falls back to a separately supported, permitted and delivered single underline', () => {
  const observations = [claim('underline.curly', false), claim('underline.single')]
  assert.deepEqual(check('underline.curly', target(observations)).action,
    {kind: 'fallback', text: 'underline.single', cause: 'support.absent'})
  assert.equal(check('underline.curly', target([...observations,
    claim('underline.single', 'never', 'preference')])).action.text, 'plain')
  assert.equal(check('underline.curly', target(observations, {
    path: {hops: [{kind: 'layer', handles: {'underline.single': 'blocked'}}], end: 'display'}
  })).action.text, 'plain')
})

test('E04 and E39 keep Screen inverse separate from the tmux usstyle control', () => {
  const e04 = record('evidence/E04.json')
  const e39 = record('evidence/E39.json')
  assert.deepEqual(e04.frames.map(row => [row.host, row.features]), [
    ['direct', ''], ['tmux', ''], ['tmux', 'hyperlinks'], ['tmux', 'usstyle'],
    ['tmux', 'hyperlinks,usstyle'], ['screen', '']
  ])
  assert.deepEqual(e39.frames.map(row => [row.host, row.features, row.underline[2], row.inverse[2]]), [
    ['direct', '', 3, false], ['tmux', '', 0, false], ['tmux', 'hyperlinks', 0, false],
    ['tmux', 'usstyle', 3, false], ['tmux', 'hyperlinks,usstyle', 3, false], ['screen', '', 1, true]
  ])
  const styled = [claim('underline.curly'), claim('underline.single')]
  const screen = snapshot(target(styled, {path: {hops: [
    {kind: 'screen', version: '4.00.03', profile: 'E04'}
  ], end: 'display'}}))
    .explain('underline.curly')
  assert.equal(screen.delivery.outcome, 'transformed')
  assert.equal(screen.advice.action.text, 'underline.single')
  assert.equal(check('underline.curly', target(styled, {path: {hops: [tmux(false)], end: 'display'}}))
    .action.text, 'underline.single')
  assert.equal(check('underline.curly', target(styled, {path: {hops: [tmux(true)], end: 'display'}}))
    .action.kind, 'use')
})

test('E54 parser cells retain independent flags, line colour and clean reset neighbours', () => {
  const evidence = record('evidence/E54.json')
  for (const run of Object.values(evidence.runs)) {
    const cells = Object.fromEntries(run.cells.slice(0, -3).map(cell => [cell.text, cell]))
    for (const [mark, flag] of Object.entries({B: 'bold', F: 'faint', I: 'italic', V: 'inverse', S: 'strike', O: 'overline'})) {
      assert.deepEqual(cells[mark].flags, [flag])
      assert.deepEqual(cells[mark.toLowerCase()].flags, [])
    }
    assert.deepEqual(cells.V.fg, [0x1000000, 3])
    assert.deepEqual(cells.V.bg, [0x1000000, 4])
    assert.deepEqual(cells.v.fg, [0x1000000, 3])
    assert.deepEqual(cells.v.bg, [0x1000000, 4])
    assert.deepEqual(['U', 'C', 'D', 'H'].map(mark => cells[mark].underline), [1, 3, 4, 5])
    assert.equal(cells.K.underline, 3)
    assert.deepEqual(cells.K.line, [0x3000000, 0xff0000])
    assert.equal(cells.L.underline, 3)
    assert.deepEqual(cells.L.line, [0x3000000, 0xffffff])
    assert.equal(cells.l.underline, 0)
    assert.deepEqual(cells.l.flags, [])
    assert.deepEqual(cells.l.fg, [0x1000000, 3])
    assert.deepEqual(cells.l.bg, [0x1000000, 4])
    for (const cell of run.cells.slice(-3)) assert.deepEqual(cell.flags, [])
  }
})

test('Native underline pixels and F41 replies remain separate from cell support', () => {
  const e22 = record('foundations/macos/E22.json')
  const e36 = record('foundations/colour/E36.json')
  const pixels = e22.hosts.wezterm.surface.calibrate
  assert.deepEqual(pixels.underline.map(row => row.filter(value => value > 0).length), [2, 0, 5, 0])
  assert.deepEqual(pixels.blank_rgb_range, [0, 0, 0])
  for (const run of Object.values(e36.runs)) {
    assert.equal(run.child.steps.length, 3)
    assert.deepEqual(run.child.steps.map(step => [step['10'].reply, step['11'].reply]),
      Array(3).fill([run.child.steps[0]['10'].reply, run.child.steps[0]['11'].reply]))
  }
  assert.equal(check('underline.colour', target([])).support, 'unknown')
  assert.equal(check('underline.colour.reset', target([])).support, 'unknown')
})
