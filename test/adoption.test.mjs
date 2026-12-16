import assert from 'node:assert/strict'
import test from 'node:test'
import {check, createSession, snapshot} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

// [LAW:behavior-not-structure] A renderer and a CLI deciding from the same facts owe the caller the same reasons.
function explain(target, operation, view = createSession(target).snapshot()) {
  const cli = snapshot(target).explain(operation)
  assert.deepEqual(cli.advice, check(operation, target))
  assert.deepEqual(view.explain(operation), cli)
  return cli
}

test('F26 • a plain diagnostic can still break the report received by a shared machine sink', () => {
  const rows = record('foundations/model/E21.json').slices.E15
  const {stdout, stderr} = rows['pipes/missing'].sinks
  const {merged} = rows['merged/missing'].sinks
  assert.equal(stderr.kind, merged.kind)
  assert.equal(JSON.parse(stdout.utf8).error.code, 'ELSPROBLEMS')
  assert.ok(merged.utf8.includes(stdout.utf8))
  assert.equal(merged.utf8.replace(stdout.utf8, ''), stderr.utf8)
  assert.throws(() => JSON.parse(merged.utf8), SyntaxError)

  const target = {output: {kind: stderr.kind}, links: 'always'}
  assert.equal(explain({...target, overlap: 'separate'}, 'hyperlink').advice.action.text, 'include-url')
  const shared = explain({...target, overlap: 'machine'}, 'hyperlink')
  assert.deepEqual(shared.advice.action, {kind: 'fallback', cause: 'sink.shared-machine', text: 'reroute'})
  assert.equal(shared.advice.support, 'unknown')
})

test('F32 • identical cursor reports conceal different grid and handler outcomes', async () => {
  // [LAW:verifiable-goals] E27a timed out during pane teardown. Use the completed E27b Screen run.
  const pipe = record('foundations/transport/E27a.json').cases['ssh-pipe']
  const pane = record('foundations/transport/E27b.json')
  const screen = pane.cases.screen
  const {receivers} = record('foundations/transport/clicks.json')
  const url = 'https://example.org/study'
  assert.equal(pipe.channel.pty, false)
  assert.equal(screen.screen_closed, true)
  assert.equal(screen.writer.stages[0].request, pipe.writer.stages[0].request)
  const cursor = Buffer.from('\x1b[3;7R').toString('hex')
  for (const [name, run, expected, replies] of [['ssh-pipe', pipe, [url], [cursor]], ['screen', screen, [], []]]) {
    assert.equal(run.exit, 0)
    assert.equal(run.parser_exit, 0)
    assert.deepEqual(run.frames.map(frame => frame.stage), ['initial', 'resize'])
    for (const [i, frame] of run.frames.entries()) {
      assert.deepEqual(run.writer.stages[i].received.map(([, raw]) => raw), [cursor])
      assert.deepEqual(frame.events.flatMap(event => event.replies), replies)
      const click = receivers[name][i]
      assert.equal(click.stage, frame.stage)
      assert.deepEqual(click.clicks, [[0, []], [3, expected], [6, []]])
      assert.deepEqual(frame.grid.labels[0].links, [null, ...Array(5).fill(expected[0] ?? null), null])
    }
  }

  const host = fixture(true)
  host.state.paired = false
  const target = {output: {kind: 'pipe'}}
  const renderer = createSession(target, host.coordinator)
  const auto = explain(target, 'hyperlink', renderer.snapshot())
  assert.equal(auto.advice.action.cause, 'sink.redirected')
  assert.equal(auto.advice.support, 'unknown')
  assert.equal((await renderer.probe({kind: 'cursor'})).outcome.reason, 'unpaired')
  assert.deepEqual(host.writes, [])
  renderer.close()
  host.clean()
  const forced = explain({...target, links: 'always'}, 'hyperlink')
  assert.equal(forced.advice.action.forced, true)
  assert.equal(forced.advice.action.text, 'include-url')
  const hop = {kind: 'screen', version: pane.screen.split(' ')[2], profile: 'E04'}
  const blocked = explain({output: {kind: 'tty'}, links: 'always',
    path: {hops: [hop], end: 'display'}}, 'hyperlink')
  assert.equal(blocked.delivery.outcome, 'blocked')
  assert.equal(blocked.delivery.at, 0)
  assert.equal(blocked.advice.action.text, 'plain-url')
})

test('F36 • identical key hooks can precede different successor lines on the same input path', async () => {
  const {runs} = record('foundations/input/E31c.json')
  const keyboard = {kind: 'keyboard'}
  for (const route of ['direct', 'ssh']) {
    const normal = runs[route + '-normal'].child
    const late = runs[route + '-late'].child
    assert.deepEqual(normal.app.keys, [{input: 'a', ctrl: true, meta: false}, {input: 'x', ctrl: false, meta: false}])
    assert.deepEqual(late.app.keys, normal.app.keys)
    for (const child of [normal, late]) {
      const event = name => child.events.find(([, kind]) => kind === name)
      const bytes = name => Buffer.from(event(name)[2], 'hex')
      const delayed = event('release')[0] > event('ready')[0]
      assert.equal(delayed, child === late)
      const host = fixture(true)
      const target = {output: {kind: 'tty'}, env: {TERM: child.term}}
      const renderer = createSession(target, host.coordinator)
      const pending = renderer.probe(keyboard, {timeoutMs: 40})
      // [LAW:no-ambient-temporal-coupling] Replay the observed order at a deterministic local deadline.
      if (delayed) host.advance(40)
      else host.send(bytes('release'))
      const {outcome, snapshot: view} = await pending
      assert.equal(outcome.possibleLateReply, delayed)
      assert.equal(view.read(keyboard)?.reply.flags, delayed ? undefined : 0)
      const raw = explain(target, 'input.raw', view)
      assert.equal(raw.advice.action.text, 'unavailable')
      assert.ok(raw.advice.reasons.some(r => r.rule === 'input.grant-required'))
      const keys = Buffer.concat([bytes('send-ctrl+a'), bytes('send-x')])
      host.send(keys)
      assert.deepEqual(host.received(), keys)
      renderer.close()
      host.state.echo = child.next.echo
      const successor = createSession(target, host.coordinator)
      const attempt = await successor.probe(keyboard)
      assert.equal(attempt.outcome.reason, delayed ? 'unresolved-reply' : 'echo')
      if (delayed) host.send(bytes('release'))
      host.send(bytes('ordinary'))
      assert.deepEqual(host.received().subarray(keys.length), bytes('read'))
      assert.equal(child.echo_visible, delayed)
      assert.equal(successor.snapshot().read(keyboard), undefined)
      assert.equal(child.restored, true)
      successor.close()
      host.clean()
    }
  }
})
