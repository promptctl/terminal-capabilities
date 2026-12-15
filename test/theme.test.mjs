import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, matchReply, parseReply, queryBytes} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const fg = {kind: 'colour', selector: 10}, bg = {kind: 'colour', selector: 11}
const bytes = hex => Buffer.from(hex, 'hex')
const output = {kind: 'tty'}
const scope = {target: 'stdout', recipient: 'pane', generation: 4}
const pane = {output, scope, path: {hops: [{kind: 'unknown'}], end: 'unknown'}}

test('F01 • a detached pane answers OSC 11 only after configuration in E01–03 and E53', async () => {
  for (const id of ['E01', 'E02', 'E03', 'E53']) {
    const run = record('evidence/' + id + '.json')
    const cases = [[run.control, 'default'], [run.configured, 'bg=#123456', ['1212', '3434', '5656']]]
    if (id === 'E03') cases.push([run.alternate, 'bg=#abcdef', ['abab', 'cdcd', 'efef']])
    for (const [row, style, rgb] of cases) {
      assert.ok(row.tmux === '3.8a' && row.attached === 0 && row.restored && row.elapsed_ms >= 150)
      assert.deepEqual([row.window_style, row.window_active_style], [style, style])
      assert.deepEqual(bytes(row.request_hex), Buffer.from(queryBytes(bg)))
      const h = fixture(true)
      const session = createSession(pane, h.coordinator)
      const pending = session.probe(bg, {timeoutMs: 150, responder: 0})
      if (row.reply_hex) h.send(bytes(row.reply_hex))
      h.advance(150)
      const {snapshot, outcome} = await pending
      assert.equal(outcome.kind, rgb ? 'reply' : 'timeout')
      assert.deepEqual(snapshot.read(bg)?.reply.rgb, rgb)
      if (rgb) assert.equal(snapshot.read(bg).responder, 0)
      assert.equal(snapshot.read(bg, 1), undefined)
      h.clean()
    }
  }
})

test('E36 • reversing the target patch changes its pixels and preserves both reported defaults', async () => {
  const {runs} = record('foundations/colour/E36.json')
  for (const [route, {host_exit, child, removed}] of Object.entries(runs)) {
    assert.ok(!host_exit && removed && child.restored && child.foreground)
    const h = fixture(true)
    const session = createSession({output, scope: {...scope, recipient: route},
      path: route === 'tmux' ? pane.path : 'direct'}, h.coordinator)
    const passive = session.snapshot().check('colour')
    assert.deepEqual(h.writes, [])
    assert.deepEqual(child.steps.map(s => s.inverse), [false, true, false])
    for (const step of child.steps) {
      for (const [query, rgb] of [[fg, ['e8e8', 'd8d8', 'c8c8']], [bg, ['1111', '2222', '3333']]]) {
        const sample = step[query.selector]
        assert.ok(sample.end_ns >= 350_000_000)
        // [LAW:no-ambient-temporal-coupling] E36 records the whole window. Only the fixture supplies arrival time.
        const sentAt = h.host.now()
        const pending = session.probe(query)
        h.advance(9)
        h.send(bytes(sample.reply))
        const {snapshot, outcome} = await pending
        const reading = snapshot.read(query)
        assert.deepEqual(reading.reply, {...query, rgb})
        assert.deepEqual(reading.timing, {sentAt, receivedAt: sentAt + 9})
        assert.deepEqual(outcome.timing, reading.timing)
        assert.equal(reading.responder, undefined)
        assert.equal(reading.generation, scope.generation)
        assert.equal(snapshot.input.scope.recipient, route)
        assert.deepEqual(snapshot.check('colour'), passive)
      }
      const [patch, plain, inverse] = step.screen.patches
      assert.deepEqual(patch, step.inverse ? inverse : plain)
      assert.notDeepEqual(plain.dominant, inverse.dominant)
      assert.equal(patch.count, 5 * step.screen.stripe[2] * step.screen.stripe[3])
    }
    h.clean()
  }
})

test('A theme change expires both reordered samples while an earlier view keeps their scope and timing', async () => {
  const h = fixture(true, true)
  const session = createSession(pane, h.coordinator)
  const first = session.probe(fg, {responder: 1})
  h.advance(3)
  h.release()
  const second = session.probe(bg)
  h.advance(2)
  h.release()
  h.advance(5)
  const background = Buffer.from('\x1b]11;rgb:0/ef/010\x1b\\')
  assert.equal(matchReply(fg, background).reason, 'different-query')
  h.send(background)
  h.send(background)
  h.advance(4)
  h.send(Buffer.from('\x1b]10;rgb:Af12/bcD/1\x07'))
  await Promise.all([first, second])
  const held = session.snapshot()
  assert.deepEqual(held.read(fg, 1).timing, {sentAt: 3, receivedAt: 14})
  assert.deepEqual(held.read(bg).timing, {sentAt: 5, receivedAt: 10})
  assert.deepEqual(held.read(fg, 1).reply.rgb, ['Af12', 'bcD', '1'])
  assert.deepEqual(held.read(bg).reply.rgb, ['0', 'ef', '010'])
  assert.equal(held.read(fg, 1).responder, 1)
  assert.equal(held.read(fg), undefined)
  assert.deepEqual(h.received(), background)
  session.invalidate('theme')
  assert.equal(session.snapshot().read(fg, 1), undefined)
  assert.equal(session.snapshot().read(bg), undefined)
  assert.equal(held.read(bg).generation, 4)
  h.clean()
})

test('A missing foreground leaves the background usable until attachment changes', async () => {
  const h = fixture(true)
  const session = createSession(pane, h.coordinator)
  const pending = session.probe(fg, {timeoutMs: 15})
  const background = session.probe(bg)
  h.send(Buffer.from('\x1b]11;rgb:0/0/0\x07'))
  await background
  h.advance(15)
  const late = Buffer.from('\x1b]10;rgb:f/f/f\x1b\\')
  h.send(late)
  assert.equal((await pending).outcome.kind, 'timeout')
  assert.deepEqual(h.received(), late)
  assert.equal(session.snapshot().read(fg), undefined)
  assert.deepEqual(session.snapshot().read(bg).reply.rgb, ['0', '0', '0'])
  session.attach({...pane, scope: {...scope, recipient: 'next', generation: 5}})
  assert.equal(session.snapshot().read(bg), undefined)
  assert.deepEqual(h.writes.map(q => Buffer.from(queryBytes(q)).toString()), ['\x1b]10;?\x07', '\x1b]11;?\x07'])
  h.clean()
})

test('F28 • silent kernel defaults coexist with different cell attributes and a cursor response', async () => {
  const {guest, qemu_exit} = record('foundations/linux/evidence/E23b.json')
  assert.ok(!qemu_exit && guest.termios_before === guest.termios_after && guest.before_hex === guest.after_hex)
  const cells = bytes(guest.after_hex)
  assert.deepEqual([...cells.subarray(4)], [88, 4, 89, 7])
  const query = stimulus => guest.queries.find(row => row.stimulus_hex === stimulus)
  assert.deepEqual(parseReply(bytes(query('1b5b366e').response_hex)), {kind: 'cursor', row: 3, column: 7})
  const h = fixture(true)
  const consoleScope = {...scope, recipient: 'tty1'}
  const session = createSession({output, scope: consoleScope, observations: [{
    scope: consoleScope, source: 'measurement', operation: 'colour', kind: 'effect',
    when: 'after', value: cells[5] !== cells[7] ? 'succeeded' : 'failed'}]}, h.coordinator)
  for (const request of [fg, bg]) {
    const sample = query(Buffer.from('\x1b]' + request.selector + ';?\x1b\\').toString('hex'))
    assert.ok(sample.elapsed_ns >= 250_000_000 && !sample.response_hex)
    const pending = session.probe(request, {timeoutMs: 250})
    h.advance(250)
    assert.equal((await pending).outcome.kind, 'timeout')
    assert.equal(session.snapshot().read(request), undefined)
  }
  const report = session.snapshot().explain('colour')
  assert.equal(report.evidence[report.after[0]].value, 'succeeded')
  assert.equal(report.observedSupport, 'unknown')
  h.clean()
})

test('F28 • GNOME Terminal returned both defaults with a working cursor control', () => {
  for (const [release, route] of [['24.04', 'direct'], ['26.04', 'direct'], ['26.04', 'tmux']]) {
    const {runs} = record('foundations/linux/evidence/ubuntu-' + release + '/E23.json')
    const {probe, application_exit_status, tmux_cleanup} = runs.find(r => r.case === 'gnome-terminal-' + route)
    assert.equal(application_exit_status, 0)
    if (route === 'tmux') assert.equal(tmux_cleanup, 'server-exited')
    assert.ok(probe.termios_restored && probe.ordinary_input.response_hex === '78')
    const {cursor_position, foreground_color, background_color} = probe.queries
    assert.deepEqual(parseReply(bytes(cursor_position.response_hex)), {kind: 'cursor', row: 1, column: 1})
    assert.deepEqual(matchReply(fg, bytes(foreground_color.response_hex)).reply.rgb, ['0000', '0000', '0000'])
    assert.deepEqual(matchReply(bg, bytes(background_color.response_hex)).reply.rgb, ['ffff', 'ffff', 'ffff'])
  }
})
