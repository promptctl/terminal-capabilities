import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, createSession, planScreen, planMode, parseReply, createFramer} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const scope = {target: 'stdout', generation: 1, recipient: 'panel'}
const output = {kind: 'browser'}
const target = {scope, output}
const claim = (operation, value = true, kind = 'support') => ({
  operation, scope, value, kind, when: 'before', source: 'measurement'})
const mode = (mode, status) => ({kind: 'mode', mode, status})
const bytes = hex => Buffer.from(hex, 'hex')

test('E59 • only the paired exit retained original history, cursor and main cells through cancellation', () => {
  for (const {variant, result} of record('evidence/E59.json').runs) {
    const restored = result.main.type === result.final.type &&
      result.main.lines.join('\n') === result.final.lines.join('\n') &&
      result.main.cursor.join() === result.final.cursor.join()
    const observations = [claim('screen.alternate'), claim('screen.main', restored),
      claim('screen.alternate', 'disabled', 'state')]
    const input = capture({...target, observations})
    const plan = planScreen(input, 'screen.alternate')
    if (variant === 'omit') {
      assert.equal(plan.action.cause, 'restore.unavailable')
      assert.equal(result.final.type, 'alternate')
    } else {
      assert.equal(plan.action.finally, 'screen.main')
      assert.equal(result.final.lines[0], 'HISTORY')
      assert.deepEqual(result.final.cursor, [3, 2])
    }
    const inherited = capture({...target, observations: [...observations.slice(0, 2),
      claim('screen.alternate', 'enabled', 'state')]})
    assert.equal(planScreen(inherited, 'screen.alternate').action.kind, 'fallback')
  }
})

test('Each screen operation needs its own route, state and restoration evidence', () => {
  for (const operation of ['cursor.absolute','cursor.relative','erase.line','erase.display','scroll.up','scroll.down']) {
    const observations = [claim(operation)]
    assert.equal(planScreen(capture({...target, observations}), operation).action.kind, 'use')
    assert.equal(planScreen(capture({...target, observations, path: 'unknown'}), operation).action.kind, 'fallback')
  }
  for (const [start, end] of [['cursor.save', 'cursor.restore'], ['cursor.hide','cursor.show'],
    ['wrap.disable','wrap.enable'], ['margins.set', 'margins.reset'], ['screen.alternate','screen.main']]) {
    const operations = [claim(start), claim(end)]
    const observations = [...operations, claim(start, 'disabled', 'state')]
    const plan = (obs, extra) => planScreen(capture({...target, observations: obs, ...extra}), start)
    assert.equal(plan(operations).action.cause, 'initial.unknown')
    assert.equal(plan(observations).action.finally, end)
    assert.equal(plan(observations, {formatter: {[end]: 'escape'}}).action.kind, 'fallback')
    assert.equal(plan([...observations, claim(end, 'deny','permission')]).action.kind, 'fallback')
  }
})

test('Modes • inherited, fixed, missing, stale and unsupported states never create cleanup work', () => {
  for (const number of [2026, 1004, 2004]) {
    const session = createSession(target)
    const next = () => planMode(session.snapshot(), number)
    assert.equal(next().status, 'unknown')
    for (const status of ['set', 'permanent-set', 'permanent-reset', 'unrecognised', 'reset']) {
      session.declare(mode(number, status))
      assert.equal(next().action.kind, status === 'reset' ? 'pair' : 'preserve')
      assert.equal(next().observed.support, 'unknown')
    }
    session.suspend()
    assert.equal(next().action.kind, 'preserve')
    session.resume()
    assert.equal(next().status, 'unknown')
  }
  const pane = createSession({...target, path: {end: 'display', hops: [{kind: 'layer',
    handles: {'frame.open': 'native', 'frame.close': 'native', 'frame.paint': 'consumed'}}]}})
  pane.declare(mode(2026, 'reset'))
  assert.equal(planMode(pane.snapshot(), 2026).action.cause, 'effect.unavailable')
  const focus = createSession({...target, observations: [claim('focus.event', false)]})
  focus.declare(mode(1004, 'reset'))
  focus.declare(mode(2004, 'reset'))
  assert.equal(planMode(focus.snapshot(), 1004).action.kind, 'preserve')
  assert.equal(planMode(focus.snapshot(), 2004).action.kind, 'pair')
})

test('F22 and E60 • close on interruption without waiting for a pending reply or inferring paint', async () => {
  for (const {child} of record('evidence/E17.json').runs) {
    assert.ok(child.calls.inside.return_ns - child.calls.inside.open_ns > 1_000_000_000)
    assert.ok(child.calls.inside.remaining.length)
  }
  for (const {child} of Object.values(record('evidence/E60.json').runs)) {
    for (const frame of child.frames) {
      const h = fixture(true)
      const session = createSession(target, h.coordinator)
      session.inject(parseReply(bytes(frame.pre)))
      const advice = planMode(session.snapshot(), 2026)
      assert.equal(advice.action.kind, 'pair')
      const pending = session.probe({kind: 'keyboard'})
      const writes = []
      let refused
      try {
        writes.push(advice.action.operation)
        h.state.frameOpen = true
        refused = session.probe({kind: 'mode', mode: 2026})
        if (frame.interrupted) throw new Error('cancel')
      } catch (e) {
        if (e.message !== 'cancel') throw e
      } finally {
        writes.push(advice.action.finally)
        h.state.frameOpen = false
      }
      assert.deepEqual(writes, ['frame.open', 'frame.close'])
      h.send(Buffer.from('\x1b[?3u'))
      assert.equal((await pending).applied, true)
      assert.equal((await refused).outcome.reason, 'open-frame')
      assert.equal(h.writes.length, 1)
      assert.equal(parseReply(bytes(frame.before)).status, 'set')
      const patch = stage => frame.images[stage].pixels.patches[0].count
      assert.equal(patch('open'), patch('baseline'))
      assert.ok(patch('closed') < patch('open'))
      h.clean()
    }
  }
})

test('E63 • replan from each delivered report, preserve the next paste and never claim a framed payload', () => {
  for (const {result, variant} of record('evidence/E63.json').runs) {
    const session = createSession(target)
    const changes = []
    for (const step of result.log) {
      if (step.phase === 'query') {
        const {mode: number} = parseReply(Buffer.from(step.data))
        if (step.answer) session.inject(parseReply(Buffer.from(step.answer)))
        const plan = planMode(session.snapshot(), number)
        if (plan.action.kind === 'pair') changes.push(number)
      } else if (step.phase === 'events') {
        const received = [], claimed = []
        const framer = createFramer(frame => {
          if (!parseReply(frame)) return false
          claimed.push(frame)
          return true
        }, chunk => received.push(...chunk))
        const input = Buffer.from(step.forwarded)
        // [LAW:effects-at-boundaries] For unframed paste the owner must not offer an ambiguous reply.
        if (step.modes[1]) for (const b of input) framer.feed(Uint8Array.of(b))
        else received.push(...input)
        framer.flush()
        assert.equal(claimed.length, 0)
        assert.deepEqual(Buffer.from(received), input)
        assert.equal(step.suppressed, step.data)
      } else if (['suspend', 'exit', 'cancel'].includes(step.phase)) {
        assert.equal(step.sent, changes.reverse().map(m => '\x1b[?' + m + 'l').join(''))
        changes.length = 0
        session.suspend()
      } else if (step.phase === 'next') {
        assert.equal(step.data, variant.paste ? '\x1b[200~next\x1b[201~' : 'next')
        session.resume()
      }
    }
    session.close()
  }
})

test('F35 • accepted editor text is independent from the successful selection', () => {
  const {cases} = record('foundations/widget/E30.json')
  for (const item of cases.slice(0, 6)) {
    const selected = item.picker_outcome === 'accept' ? 'bravo' : ''
    assert.equal(bytes(item.selected_hex).toString(), selected)
    const delivered = item.report_treatment === 'forward'
    assert.equal(item.paste_before, delivered)
    assert.equal(bytes(item.accepted_hex).toString(), delivered ? 'prefix' + selected + 'A\x01B' : 'Bprefix' + selected + 'A')
    assert.equal(item.fzf_status, selected ? '0' : '130')
  }
})

test('An inactive alternate screen is a baseline, disabled one-way operations remain blocked', () => {
  const observations = [claim('cursor.absolute'), claim('cursor.absolute', 'disabled', 'state')]
  assert.equal(planScreen(capture({...target, observations}), 'cursor.absolute').action.cause, 'operation.disabled')
})
