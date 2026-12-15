import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, parseReply} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const cursor = {kind: 'cursor'}
const output = {kind: 'tty'}
const scope = {target: 'stdout', generation: 1, recipient: 'editor'}
const layer = handling => ({kind: 'layer', handles: {'cursor.query': handling}})
const path = {hops: [layer('native'), layer('answered')], end: 'display'}
const target = {scope, output, path}
const answer = Buffer.from('\x1b[1;2R')

test('F56 • report coordinates without clamping, assuming origin or inferring pending wrap', async () => {
  const expected = {
    direct: [[5, 7], [2, 7], [6, 1], [6, 2], [8, 80], [8, 2]],
    tmux: [[5, 7], [5, 7], [5, 81], [6, 2], [8, 81], [8, 2]]
  }
  for (const [route, {child}] of Object.entries(record('evidence/E51.json').runs)) {
    const h = fixture(true)
    const session = createSession({scope, output, path: route === 'tmux' ? 'unknown' : 'direct'}, h.coordinator)
    assert.equal(session.snapshot().read(cursor), undefined)
    assert.deepEqual(h.writes, [])
    const positions = []
    for (const step of child.steps) {
      session.invalidate('output')
      assert.equal(session.snapshot().read(cursor), undefined)
      const pending = session.probe(cursor)
      for (const byte of Buffer.from(step.reply, 'hex')) h.input.feed(Uint8Array.of(byte))
      const reading = (await pending).snapshot.read(cursor)
      assert.equal(reading.responder, undefined)
      positions.push([reading.reply.row, reading.reply.column])
    }
    assert.deepEqual(positions, expected[route])
    h.clean()
  }
})

test('F32 • identical positions in 18 frames, with a different Zellij outer row', () => {
  let count = 0
  const seen = new Set()
  for (const suffix of 'abc') {
    const {cases} = record('foundations/transport/E27' + suffix + '.json')
    for (const [name, row] of Object.entries(cases)) {
      if ('failure' in row) continue
      assert.ok(row.removed && !row.exit && !row.parser_exit && !seen.has(name))
      if (name === "ssh-pipe") assert.equal(row.channel.pty, false)
      else assert.ok(row.writer.restored)
      seen.add(name)
      for (const [i, step] of row.writer.stages.entries()) {
        const frame = row.frames[i]
        const received = step.received.map(([, hex]) => hex).join('')
        assert.deepEqual(parseReply(Buffer.from(received, 'hex')), {...cursor, row: 3, column: 7})
        assert.equal(frame.events.some(event => event.replies.includes(received)),
          ['direct', 'ssh-pty', 'ssh-pipe'].includes(name))
        if (name === 'zellij') assert.equal(frame.grid.cursor[1] + 1, 4)
        ++count
      }
    }
  }
  assert.equal(count, 18)
  assert.ok(seen.has('zellij'))
})

test('Known upstream answer belongs to the pane, even with a display beyond it', async () => {
  const h = fixture(true, true)
  const session = createSession(target, h.coordinator)
  await assert.rejects(session.probe(cursor, {responder: 2}), RangeError)
  const pending = session.probe(cursor)
  h.advance(7)
  h.release()
  h.advance(11)
  h.send(answer)
  const {snapshot} = await pending
  const pane = snapshot.read(cursor, 1)
  assert.equal(pane.responder, 1)
  // [LAW:verifiable-goals] Subtract two observations on the host clock. Exclude queueing time.
  assert.deepEqual(pane.timing, {sentAt: 7, receivedAt: 18})
  assert.equal(snapshot.read(cursor, 2), undefined)
  session.invalidate('resize')
  assert.equal(session.snapshot().read(cursor, 1), undefined)
  assert.equal(pane.reply.row, 1)
  h.clean()
})

test('A key that overlaps CPR stays with its owner at planning, dispatch and receipt', async () => {
  const h = fixture(true, true)
  h.state.cursor = 'ambiguous'
  const session = createSession(target, h.coordinator)
  assert.equal((await session.probe(cursor)).outcome.reason, 'cursor-key-overlap')
  h.state.cursor = 'exclusive'
  const queued = session.probe(cursor)
  h.state.cursor = 'ambiguous'
  h.release()
  assert.equal((await queued).outcome.reason, 'cursor-key-overlap')
  assert.deepEqual(h.writes, [])
  h.state.cursor = 'exclusive'
  const pending = session.probe(cursor)
  h.release()
  h.state.cursor = 'ambiguous'
  h.send(answer)
  assert.deepEqual(h.received(), answer)
  session.invalidate('output')
  assert.equal((await pending).outcome.kind, 'retired')
  h.send(answer)
  assert.deepEqual(h.received(), Buffer.concat([answer, answer]))
  assert.equal((await session.probe(cursor)).outcome.reason, 'unresolved-reply')
  assert.equal(session.snapshot().read(cursor, 1), undefined)
  h.clean()
})
