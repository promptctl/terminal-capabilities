// M06.3. One application input loop, two independently assessed writers.
import {readSync, writeSync, fstatSync} from 'node:fs'
import {isatty} from 'node:tty'
import {check, snapshot, createSession, createCoordinator, createFramer, queryBytes} from 'terminal-capabilities'

const control = Number(process.env.CONTROL_FD)
const now = () => performance.now()
const start = now()
const log = {writers: [], claims: 0, active: 0, timers: 0, raw: [], keys: [], line: []}
const input = process.stdin
const request = {kind: 'cursor'}
const streams = [0, 1, 2].map(fd => {
  if (isatty(fd)) return 'tty'
  if (fstatSync(fd).isFIFO()) return 'pipe'
  throw Error('wrong transport')
})
log.streams = streams
function send(fd, data) {
  if (writeSync(fd, data) !== data.length) throw Error('short write')
}
let callback, handed = false
let keysReady, lineReady
const keys = new Promise(resolve => { keysReady = resolve })
const line = new Promise(resolve => { lineReady = resolve })
const parser = createFramer(frame => callback?.(frame) ?? false, chunk => {
  log.keys.push(...chunk)
  if (log.keys.length >= 2) keysReady()
})
// [LAW:effects-at-boundaries] The successor takes over the host dispatch point, never another stdin listener.
function dispatch(chunk) {
  log.raw.push(chunk.toString('hex'))
  if (!handed) parser.feed(chunk)
  else {
    log.line.push(...chunk)
    if (chunk.includes(10)) lineReady()
  }
}
// [LAW:no-ambient-temporal-coupling] Establish descriptor startup independently of the host's raw interval.
const gate = Buffer.alloc(1)
send(control, 'L')
if (readSync(control, gate) !== 1 || gate[0] !== 82) throw Error('missing input owner')
input.on('data', dispatch)
function writer(fd) {
  const paired = streams[0] === 'tty' && streams[fd] === 'tty' && fstatSync(0).rdev === fstatSync(fd).rdev
  return createCoordinator({
    now,
    inspect: () => ({paired, owned: !handed, echo: handed, paste: parser.pasting,
      frameOpen: false, buffered: parser.pending ? 'pending' : 'empty', history: 'ordered'}),
    schedule(at, run) {
      log.timers++
      const timer = setTimeout(run, Math.ceil(at - now()))
      return () => { clearTimeout(timer); log.timers-- }
    },
    claim(offer) {
      if (callback) throw Error('duplicate claim')
      log.claims++
      log.active++
      callback = offer
      log.listeners = input.listenerCount('data')
      return () => { callback = undefined; log.active--; parser.flush() }
    },
    write(query, begin, report) {
      if (begin()) {
        send(fd, queryBytes(query))
        report('sent')
      }
      return () => {}
    }
  })
}

function render(advice) {
  const url = 'https://example.org/study'
  const text = advice.action.kind === 'use' ? '\x1b]8;;' + url + '\x07there\x1b]8;;\x07' : 'there'
  return Buffer.from('[' + text + '] ' + url)
}

// [LAW:domain-language] The launcher supplies endpoint support. That still leaves transport and input pairing.
const owners = [writer(1), writer(2)]
const sessions = owners.map((owner, index) => {
  const fd = index + 1
  const scope = {target: 'output-' + fd, recipient: 'view', generation: 1}
  const target = {scope, output: {kind: streams[fd]}, path: 'direct',
    observations: [{when: 'before', kind: 'support', value: true, operation: 'hyperlink', source: 'host', scope}]}
  const auto = check('hyperlink', target)
  const selected = process.argv.includes('--force') ? {...target, links: 'always'} : target
  const cli = check('hyperlink', selected)
  const session = createSession(selected, owner)
  const view = session.snapshot()
  const frames = [render(auto), render(cli), render(view.check('hyperlink'))]
  const bytes = Buffer.concat(frames.flatMap(frame => [frame, Buffer.from('|\r\n')]))
  send(fd, bytes)
  log.writers.push({fd, auto: auto.action, cli: snapshot(selected).explain('hyperlink'),
    interactive: view.explain('hyperlink'), frame: bytes.toString('hex')})
  return session
})
log.listenerCount = input.listenerCount('data')
const requests = sessions.map(session => session.probe(request, {timeoutMs: 250}))
send(control, 'S')
const results = await Promise.all(requests)
log.outcomes = results.map(r => ({...r.outcome, applied: r.applied}))
log.duration = now() - start
await keys
for (const session of sessions) session.close()
parser.flush()
handed = true
log.pending = owners.map(owner => owner.unresolved())
send(control, 'H')
if (readSync(control, gate) !== 1 || gate[0] !== 71) throw Error('bad handoff')
await line
input.off('data', dispatch)
input.pause()
log.remaining = input.listenerCount('data')
log.elapsed = now() - start
send(control, Buffer.from(JSON.stringify(log)))
