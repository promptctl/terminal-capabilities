import {EventEmitter} from 'node:events'
import assert from 'node:assert/strict'
import test from 'node:test'
import {watchLayout, capture, detectGeometry} from 'terminal-capabilities'

const grid = () => Object.assign(new EventEmitter(), {columns: 20, rows: 6, isTTY: true})
const context = {id: 'left', font: 'A', providers: [{name: 'ascii', version: '1', measure: s => s.length}]}
const samples = [{text: 'a', cells: 1}]

test('one borrowed listener serves two components through resize and rejects a late measurement', async () => {
  const stream = grid().on('resize', () => {})
  detectGeometry(stream)
  assert.equal(stream.listenerCount('resize'), 1)
  const watch = watchLayout(stream, () => ({context}))
  const initial = watch.current
  assert.equal(initial.geometry.columns, 20)
  assert.ok(watch.calibrate(initial, samples))
  const held = watch.current
  assert.equal(held.width.measure('first').cells, 5)
  const late = Promise.resolve().then(() => watch.calibrate(held, samples))
  const seen = []
  const listener = view => seen.push(view.geometry.columns)
  const a = watch.subscribe(listener), b = watch.subscribe(listener)
  assert.equal(stream.listenerCount('resize'), 2)
  a()
  a()
  stream.columns = 14
  stream.emit('resize')
  assert.equal(watch.current.width, undefined)
  stream.columns = 20
  stream.emit('resize')
  assert.equal(await late, false)
  assert.deepEqual(seen, [14, 20])
  b()
  watch.refresh()
  assert.equal(seen.length, 2)
  watch.close()
  watch.close()
  assert.equal(stream.listenerCount('resize'), 1)
  assert.equal(watch.refresh(), false)
  assert.equal(watch.calibrate(watch.current, samples), false)
  assert.throws(() => watch.subscribe(listener), /closed/)
})

test('host refresh reuses only applicable calibration and preserves original logical text', () => {
  const grid = () => detectGeometry({kind: 'browser', columns: 16, rows: 5})
  const text = capture({output: {kind: 'browser'}})
  const right = watchLayout(grid, () => ({context: {...context, id: 'right'}, samples}))
  const other = right.current
  for (const change of [{font: 'B'}, {id: 'new client'}, {providers: [{...context.providers[0], version: '2'}]}]) {
    let profile = {context, samples, text}
    const watch = watchLayout(grid, () => profile)
    const held = watch.current
    assert.equal(held.planText('ب12A').action.text, 'ب12A')
    profile = {context, text}
    watch.refresh()
    assert.equal(watch.current.width, held.width)
    profile = {context: {...context, ...change}}
    watch.refresh()
    assert.equal(watch.current.width, undefined)
    assert.equal(watch.current.planText, undefined)
    assert.equal(watch.calibrate(held, samples), false)
    assert.equal(right.current, other)
    assert.equal(other.width.measure('new').cells, 3)
    watch.close()
  }
  right.close()
})

test('a provider or a subscriber can replace the grid during delivery', () => {
  const output = grid()
  const provider = {...context.providers[0], measure(s) { output.emit('resize'); return s.length }}
  const watch = watchLayout(output, () => ({context: {...context, providers: [provider]}}))
  const seen = []
  watch.subscribe(view => { if (view.geometry.columns === 19) { output.columns = 18; watch.refresh() } })
  watch.subscribe(view => seen.push(view.geometry.columns))
  output.columns = 19
  assert.equal(watch.calibrate(watch.current, samples), false)
  assert.deepEqual(seen, [18])
  assert.equal(watch.current.width, undefined)
  watch.close()
})

test('unsubscription during delivery and an exception do not silence another active subscriber', () => {
  const watch = watchLayout(grid())
  let calls = 0
  watch.subscribe(() => { off(); throw Error('consumer') })
  const off = watch.subscribe(() => assert.fail())
  watch.subscribe(() => { calls++ })
  assert.throws(() => watch.refresh(), AggregateError)
  assert.equal(calls, 1)
  watch.close()
})
