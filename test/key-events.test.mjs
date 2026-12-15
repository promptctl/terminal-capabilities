import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import {keyEventStrategy} from 'terminal-capabilities'

const e61 = JSON.parse(readFileSync(new URL('../research/evidence/E61d.json', import.meta.url), 'utf8'))
const e61g = JSON.parse(readFileSync(new URL('../research/evidence/E61g.json', import.meta.url), 'utf8'))
const scope = Object.freeze({provider: 'kitty', version: '0.51.1', route: 'direct',
  screen: 'ink-alternate', attachmentGeneration: 'generation-1'})

const observation = (values = {}) => ({scope, encoding: 'kitty-events', key: 'ctrl+c', phase: 'press',
  source: 'synthetic', wireReceived: true, dispatched: true, ...values})

test('E61d direct flags 3 delivers press and release, while the relay removed release only', () => {
  const events = e61.runs.direct.child.modes.kitty_events.events.ctrl_c
  assert.equal(events.raw_hex, '1b5b39393b35751b5b39393b353a3375')
  assert.deepEqual(events.callbacks.map(row => row.key.eventType), ['press', 'release'])
  const measured = phase => ({scope, encoding: 'kitty-events', key: 'ctrl+c', phase,
    source: 'synthetic', wireReceived: Boolean(events.raw_hex),
    dispatched: events.callbacks.some(row => (row.key.eventType || 'press') === phase)})
  const drop = e61.runs.direct.child.modes.kitty_events.drop_proxy
  assert.equal(drop.dropped_trial.dropped_hex, drop.target_release_hex)
  assert.deepEqual(drop.dropped_trial.callbacks.map(row => row.key.eventType), ['press'])
  assert.equal(drop.injected_release_control.raw_hex, drop.target_release_hex)
  assert.deepEqual(drop.injected_release_control.callbacks.map(row => row.key.eventType), ['release'])

  const strategy = keyEventStrategy({scope, observations: [
    measured('press'), measured('release')
  ], preference: ['kitty-events', 'legacy'], fallback: 'legacy'})
  assert.equal(strategy.choose('ctrl+c', 'release').encoding, 'kitty-events')
  const result = strategy.choose('ctrl+c', 'release')
  assert.equal('key' in result, false)
  assert.equal(JSON.stringify(result).includes('ctrl+c'), false)

  const changed = {...events, callbacks: events.callbacks.filter(row => row.key.eventType !== 'release')}
  const changedStrategy = keyEventStrategy({scope, observations: [
    measured('press'), {...measured('release'), dispatched: changed.callbacks.some(row => row.key.eventType === 'release')}
  ], preference: ['kitty-events', 'legacy'], fallback: 'legacy'})
  assert.equal(changedStrategy.choose('ctrl+c', 'release').outcome, 'wire-only')
})

test('E61g tmux legacy Ctrl+C relay drop and injected arm remain separate evidence', () => {
  const proxy = e61g.runs.tmux.child.modes.legacy.drop_proxy
  assert.equal(proxy.target_hex, '03')
  assert.equal(proxy.control.raw_hex, '03')
  assert.equal(proxy.control.callbacks.length, 1)
  assert.equal(proxy.dropped_trial.dropped_hex, '03')
  assert.equal(proxy.dropped_trial.callbacks.length, 0)
  assert.equal(proxy.injected_control.raw_hex, '03')
  assert.equal(proxy.injected_control.callbacks.length, 1)
  assert.equal(e61g.runs.tmux.child.query_only.reply_hex, '')
})

test('a missing event, wire-only result, or contradictory result uses the explicit fallback', () => {
  const strategy = keyEventStrategy({scope, observations: [
    observation({phase: 'repeat', wireReceived: true, dispatched: false}),
    observation({encoding: 'legacy', phase: 'repeat', wireReceived: true, dispatched: false}),
    observation({phase: 'release', wireReceived: false, dispatched: false}),
    observation({phase: 'press', dispatched: true}),
    observation({phase: 'press', dispatched: false})
  ], preference: ['kitty-events', 'legacy'], fallback: 'legacy'})
  assert.deepEqual(strategy.choose('ctrl+c', 'repeat'), {
    kind: 'fallback', encoding: 'legacy', source: 'fallback', outcome: 'wire-only', tried: ['kitty-events', 'legacy']
  })
  assert.deepEqual(strategy.choose('ctrl+c', 'release'), {
    kind: 'fallback', encoding: 'legacy', source: 'fallback', outcome: 'no-host-bytes', tried: ['kitty-events']
  })
  assert.deepEqual(strategy.choose('ctrl+c', 'press'), {
    kind: 'fallback', encoding: 'legacy', source: 'fallback', outcome: 'conflicted', tried: ['kitty-events']
  })
  assert.deepEqual(strategy.choose('x', 'press'), {
    kind: 'fallback', encoding: 'legacy', source: 'fallback', outcome: 'unmeasured', tried: []
  })
})

test('injected controls cannot establish support, and measurements are isolated by route and generation', () => {
  const input = [observation({source: 'injected'})]
  const options = {scope, observations: input, preference: ['kitty-events'], fallback: 'legacy'}
  const strategy = keyEventStrategy(options)
  input.push(observation({source: 'physical', dispatched: true}))
  options.fallback = 'legacy'
  assert.equal(strategy.choose('ctrl+c', 'press').outcome, 'unmeasured')
  assert.equal(strategy.choose('ctrl+c', 'press').encoding, 'legacy')

  const physical = keyEventStrategy({scope, observations: [observation({source: 'physical'})],
    preference: ['kitty-events'], fallback: 'legacy'})
  assert.equal(physical.choose('ctrl+c', 'press').source, 'physical')
  const otherGeneration = keyEventStrategy({scope: {...scope, attachmentGeneration: 'generation-2'},
    observations: [observation()], preference: ['kitty-events'], fallback: 'legacy'})
  assert.equal(otherGeneration.choose('ctrl+c', 'press').outcome, 'unmeasured')
  const pane = keyEventStrategy({scope: {...scope, route: 'pane'}, observations: [observation()],
    preference: ['kitty-events'], fallback: 'legacy'})
  assert.equal(pane.choose('ctrl+c', 'press').outcome, 'unmeasured')
})

test('JSON strings cannot establish wire delivery', () => {
  assert.throws(() => keyEventStrategy({scope, observations:[observation({wireReceived:'false', dispatched:'false'})],
    preference:['kitty-events'], fallback:'legacy'}), TypeError)
})

test('Two missing keyboard identities or unsupported encodings cannot create a delivery claim', () => {
  const valid = {scope, preference:['kitty-events'], fallback:'legacy', observations:[observation()]}
  assert.throws(() => keyEventStrategy({...valid, scope:{}, observations:[observation({scope:{}})]}), TypeError)
  assert.throws(() => keyEventStrategy({...valid, observations:[observation({scope:{}})]}), TypeError)
  assert.throws(() => keyEventStrategy({...valid, preference:['other'], observations:[observation({encoding:'other'})]}), TypeError)
  assert.throws(() => keyEventStrategy({...valid, fallback:undefined}), TypeError)
})
