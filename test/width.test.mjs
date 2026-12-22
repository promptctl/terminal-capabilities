import assert from 'node:assert/strict'
import test from 'node:test'
import {widthStrategy} from 'terminal-capabilities'
import {record} from './records.mjs'

const texts = ['x', 'e\u0301', '·', '中', '❤︎', '❤️', '🇺🇸', '👩‍💻']
const cpr = hex => {
  const match = /^\x1b\[(\d+);(\d+)R$/.exec(Buffer.from(hex, 'hex').toString('utf8'))
  assert.ok(match, `invalid CPR ${hex}`)
  return [Number(match[2]), Number(match[1])]
}
const at = (grid, row, text, column) => ({grid, row, text, column})

test('C4.3 • E56a preserves direct and pane measurements, including edge divergence', () => {
  const e = record('evidence/E56a.json')
  const make = route => {
    const child = e.runs[route].child
    assert.deepEqual(child.size, [80, 24])
    assert.equal(child.restored, true)
    assert.equal(child.start.reply, '1b5b333b3752')
    assert.equal(child.end.reply, '1b5b333b3752')
    assert.equal(child.mode.sent, '1b5b3f323032372470')
    assert.equal(child.mode.reply, '1b5b3f323032373b302479')
    const observations = child.samples.map((sample, index) => {
      const column = index < texts.length ? 1 : 80
      const text = texts[index % texts.length]
      const cursor = cpr(sample.sample.reply)
      const nextCursor = cpr(sample.sentinel.reply)
      return {text, column, ...(column === 1 ? {cells: cursor[0] - column} : {}), cursor, nextCursor}
    })
    return widthStrategy({grid: {id: `${route}-80x24`, columns: 80, rows: 24}, row: 5,
      provider: route === 'direct' ? 'kitty direct' : 'kitty via tmux', version: e.build,
      unicode: null, source: 'measured', observations})
  }
  const direct = make('direct'), pane = make('tmux')
  assert.equal(direct.lookup(at('direct-80x24', 5, '🇺🇸', 80)).cursor[1], 6)
  assert.equal(pane.lookup(at('tmux-80x24', 5, '🇺🇸', 80)).cursor[0], 81)
  assert.deepEqual(direct.lookup(at('direct-80x24', 5, '🇺🇸', 80)).nextCursor, [6, 6])
  assert.deepEqual(pane.lookup(at('tmux-80x24', 5, '🇺🇸', 80)).nextCursor, [2, 6])
  assert.equal(direct.lookup(at('direct-80x24', 5, 'x', 81)), null)
  assert.equal(direct.lookup(at('other-grid', 5, 'x', 1)), null)
})

test('C4.3 • E56b keeps xterm.js edge positions and mode separate from glyph claims', () => {
  const e = record('evidence/E56b.json')
  assert.equal(e.engine_version, '6.0.0')
  assert.equal(e.decrqm_2027.reply_hex, '1b5b3f323032373b302479')
  assert.equal(e.cleanup.terminal_disposed, true)
  for (const sample of e.samples) {
    assert.equal(sample.text, ({ascii: texts[0], combining: texts[1], middle_dot: texts[2], wide: texts[3],
      heart_text: texts[4], heart_emoji: texts[5], flag: texts[6], zwj: texts[7]})[sample.name])
    assert.equal(sample.utf8_hex, Buffer.from(sample.text).toString('hex'))
    assert.deepEqual(cpr(sample.reply_hex), [sample.cursor[0] + 1, sample.cursor[1] + 1])
    assert.deepEqual(cpr(sample.next_reply_hex), [sample.next_cursor[0] + 1, sample.next_cursor[1] + 1])
    assert.equal(sample.next_sent_hex, '591b5b366e')
  }
  const x = e.samples.find(sample => sample.name === 'ascii' && sample.column === 80)
  assert.deepEqual(cpr(x.reply_hex), [81, 5])
  assert.deepEqual(cpr(x.next_reply_hex), [2, 6])
})

test('C4.3 • E07 records cursor advances without supplying a universal width', () => {
  const e = record('evidence/E07.json')
  assert.equal(e.grid[0], 80)
  const measured = Object.fromEntries(e.samples.map(s => [s.text, s.result.cursor[0] - s.origin.cursor[0]]))
  assert.deepEqual(measured, {'é': 1, '中': 2, '👩‍💻': 2, '🇺🇸': 2, '❤️': 1})
  const supplied = widthStrategy({grid: {id: 'caller-grid', columns: 80, rows: 24}, row: 1,
    provider: 'application width table', version: 'rev-4', unicode: null, source: 'supplied',
    observations: [{text: '❤️', column: 1, cells: measured['❤️']}]})
  assert.equal(supplied.lookup(at('caller-grid', 1, '❤️', 1)).cells, 1)
  assert.equal(supplied.lookup(at('caller-grid', 2, '❤️', 1)), null)
})

test('C4.3 • E51 preserves pane coordinates and pending-wrap outcomes', () => {
  const e = record('evidence/E51.json')
  const direct = e.runs.direct.child.steps
  const tmux = e.runs.tmux.child.steps
  assert.deepEqual(cpr(direct[2].reply), [1, 6])
  assert.deepEqual(cpr(tmux[2].reply), [81, 5])
  assert.deepEqual(cpr(direct[3].reply), [2, 6])
  assert.deepEqual(cpr(tmux[3].reply), [2, 6])
})

test('C4.3 • provider snapshots are replaceable and do not retain caller mutations', () => {
  const observations = [{text: 'x', column: 1, cells: 1}]
  const first = widthStrategy({grid: {id: 'g', columns: 80, rows: 24}, row: 1,
    provider: 'measured A', version: '1', unicode: null, source: 'measured', observations})
  observations[0].cells = 9
  observations.push({text: 'y', column: 1, cells: 2})
  const second = widthStrategy({grid: {id: 'g', columns: 80, rows: 24}, row: 1,
    provider: 'supplied B', version: '2', unicode: '16.0', source: 'supplied',
    observations: [{text: 'x', column: 1, cells: 2}]})
  assert.equal(first.lookup(at('g', 1, 'x', 1)).cells, 1)
  assert.equal(first.lookup(at('g', 1, 'y', 1)), null)
  assert.equal(second.lookup(at('g', 1, 'x', 1)).cells, 2)
  assert.equal(first.unicode, null)
  assert.equal(Object.isFrozen(first.lookup(at('g', 1, 'x', 1))), true)
})

import {calibrateWidth, detectGeometry} from 'terminal-capabilities'

const grid = detectGeometry({isTTY: true, columns: 8, rows: 4})
const points = {name: 'points', version: '1', measure: t => [...t].length}
const columns = {name: 'columns', version: '1', measure: t => [...t.replaceAll('中', 'xx')].length}
const context = {id: 'pane', font: 'initial', providers: [points, columns]}
const sample = [{text: 'x', cells: 1}, {text: '中', cells: 2}]

test('Only matching providers may predict a new label on the measured grid', () => {
  const result = calibrateWidth(grid, context, sample)
  assert.deepEqual(result.compatible, [{name: 'columns', version: '1'}])
  assert.deepEqual(result.measure('ab中'), {action: 'fit', cells: 4})
  assert.deepEqual(result.measure('ab中', 5), {action: 'edge', cells: 4})
  assert.deepEqual(result.measure('ab中', 6), {action: 'reflow', cells: 4})
  assert.deepEqual(result.measure('A\tB'), {action: 'plain', reason: 'controls'})
  assert.equal(result.appliesTo(grid, context), true)
  for (const change of [{font: 'larger'}, {id: 'other'}, {providers: [points, {...columns, version: '2'}]}]) {
    assert.equal(result.appliesTo(grid, {...context, ...change}), false)
  }
  assert.equal(result.appliesTo(detectGeometry({kind: 'browser', rows: 4, columns: 8}), context), false)
  assert.throws(() => result.measure('abc', 9), RangeError)
})

test('No model, disagreement and unavailable measurements have distinct conservative results', () => {
  const prediction = (observations, options = context, surface = grid) =>
    calibrateWidth(surface, options, observations).measure('a中')
  assert.equal(prediction([]).reason, 'insufficient')
  assert.equal(prediction([{text: '12345678', cells: 8}]).reason, 'insufficient')
  assert.equal(prediction([sample[0]]).reason, 'disagreement')
  assert.equal(prediction([{text: 'x', cells: 2}]).reason, 'incompatible')
  assert.equal(prediction(sample, context, detectGeometry({kind: 'pipe'})).reason, 'grid')
  const provider = {...columns, measure: t => t.length === 1 ? columns.measure(t) : undefined}
  assert.equal(prediction(sample, {...context, providers: [provider]}).reason, 'unmeasured')
  assert.throws(() => prediction([{text: 'a', cells: -1}]), TypeError)
})

test('A missing calibration observation cannot establish incompatibility', () => {
  const ascii = {...points, measure: text => /^[ -~]+$/.test(text) ? text.length : undefined}
  const strategy = calibrateWidth(grid, {...context, providers: [ascii]}, sample)
  assert.deepEqual(strategy.measure('abc'), {action: 'plain', reason: 'insufficient'})
})

test('A changed provider receiver cannot supply a prediction under its previous version', () => {
  const provider = {...points, measure(t) { return this.version === '1' ? columns.measure(t) : t.length }}
  const original = {...context, providers: [{...provider}]}
  const width = calibrateWidth(grid, {...context, providers: [provider]}, sample)
  assert.equal(width.measure('aa中', 6).action, 'reflow')
  provider.version = '2'
  assert.equal(width.appliesTo(grid, original), false)
  assert.deepEqual(width.measure('aa中', 6), {action: 'plain', reason: 'stale'})
})
