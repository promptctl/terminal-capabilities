import assert from 'node:assert/strict'
import {EventEmitter} from 'node:events'
import test from 'node:test'
import {detectColours, detectColoursSync, hasDarkBackground} from 'terminal-capabilities'
import {readColours} from '../dist/colour-streams.js'

function terminal() {
  const sent = [], held = []
  const input = Object.assign(new EventEmitter(), {
    isTTY: true, isRaw: false, readable: true, readableEncoding: null, readableLength: 0, readableFlowing: null,
    setRawMode(raw) { this.isRaw = raw },
    pause() { this.readableFlowing = false },
    unshift(chunk) { held.unshift(Buffer.from(chunk)); this.readableLength += chunk.length }
  })
  const output = Object.assign(new EventEmitter(), {
    isTTY: true, writable: true, writableCorked: 0, writableLength: 0,
    write(bytes, done) { sent.push(Buffer.from(bytes).toString()); done(); return true }
  })
  const feed = text => input.emit('data', Buffer.from(text, 'binary'))
  const restored = () => {
    assert.equal(input.isRaw, false)
    assert.equal(input.readableFlowing, null)
    assert.deepEqual(input.eventNames(), [])
    assert.deepEqual(output.eventNames(), [])
    return Buffer.concat(held).toString('binary')
  }
  return {input, output, feed, restored, sent, env: {COLORFGBG: '0;15'}}
}

const fg = '\x1b]10;rgb:f/80/1234\x07'
const bg = '\x1b]11;rgb:0/0/0\x1b\\'

test('indices describe a hint even when the same index can have different RGB', async () => {
  for (const [value, theme] of [['7;0','dark'], ['0;default;8','dark'], ['0;7','light'], ['default;15','light'],
    ['0;16','neutral'], ['0;256','neutral'], ['0;','neutral'], ['9','neutral'], ['0;0oops','neutral']]) {
    const result = detectColoursSync({env: {COLORFGBG: value}})
    assert.equal(result.theme, theme, value)
    assert.equal(result.source, theme === 'neutral' ? 'unknown' : 'COLORFGBG')
    assert.equal(result.background, null)
  }
  const t = {env: {}, query: 'never', get input() { assert.fail() }, get output() { assert.fail() }}
  assert.equal((await detectColours(t)).theme, 'neutral')
  assert.equal(await hasDarkBackground(t), true)
  assert.equal(await hasDarkBackground({...terminal(), timeoutMs: 0}), false)
  await assert.rejects(detectColours({timeoutMs: Infinity}), RangeError)
  await assert.rejects(detectColours({query: 'always'}), TypeError)
})

test('keep keys, paste, duplicate, malformed and suffix bytes around two split reports', async () => {
  const t = terminal()
  const answer = detectColours(t)
  const paste = '\x1b[200~' + fg + '\x1b[201~'
  const malformed = '\x1b]11;rgb:f/gg/0\x07'
  assert.deepEqual(t.sent, ['\x1b]10;?\x07','\x1b]11;?\x07'])
  assert.equal(t.input.isRaw, true)
  assert.equal((await detectColours(t)).reasons.foreground, 'busy')
  t.feed('\xff' + paste + malformed + bg.slice(0,-1))
  t.feed('\\' + bg + fg + 'x\x1b[')
  const result = await answer
  assert.equal(result.foreground, '#ff8012')
  assert.equal(result.background, '#000000')
  assert.equal(result.source, 'OSC 11')
  assert.equal(result.theme, 'dark')
  assert.deepEqual(result.indices, {foreground: 0, background: 15})
  assert.equal(t.restored(), '\xff' + paste + malformed + bg + 'x\x1b[')
})

test('classify the full precision background and ask only for what the caller needs', async () => {
  const t = terminal()
  const answer = hasDarkBackground(t)
  assert.deepEqual(t.sent, ['\x1b]11;?\x07'])
  t.feed('\x1b]11;rgb:8000/8000/8000\x07')
  assert.equal(await answer, false)
  t.restored()
  const next = detectColours(t)
  t.feed(fg + '\x1b]11;rgb:7fff/7fff/7fff\x07')
  assert.equal((await next).theme, 'dark')
  t.restored()
})

test('a timed out selector remains unresolved on the next call', async () => {
  const t = terminal()
  const timers = new Set()
  let now = 0
  const clock = {performance: {now: () => now},
    setTimeout(callback, ms) { assert.equal(ms, 75); timers.add(callback); return callback },
    clearTimeout(handle) { timers.delete(handle) }}
  const pending = readColours(t, 'both', 75, clock)
  t.feed(fg)
  assert.equal(timers.size, 1)
  now = 75
  t.feed(bg)
  const result = await pending
  assert.equal(result.foreground.reason, 'reply')
  assert.deepEqual(result.background, {reason: 'timeout', possibleLateReply: true})
  assert.equal(timers.size, 0)
  assert.equal(t.restored(), bg)
  assert.equal((await detectColours(t)).reasons.background, 'unresolved-reply')
  assert.equal(t.sent.length, 2)
})

test('never borrow raw, encoded, buffered, paused, redirected or owned streams', async () => {
  for (const change of [{isRaw:true}, {readableEncoding:'utf8'}, {readableLength:1},
    {readableFlowing:false}, {readableFlowing:true}, {isTTY:false}]) {
    const t = terminal()
    Object.assign(t.input, change)
    assert.equal((await detectColours(t)).source, 'COLORFGBG')
    assert.deepEqual(t.sent, [])
  }
  const t = terminal()
  t.input.on('readable', assert.fail)
  assert.equal((await detectColours(t)).reasons.background, 'busy')
  assert.equal(t.input.listenerCount('readable'), 1)
  assert.equal((await detectColours({env: {}, output: {isTTY: false}, get input() { assert.fail() }}))
    .reasons.background, 'not-tty')
  assert.equal((await detectColours({env: {TERM: 'dumb'}, get output() { assert.fail() }})).reasons.background, 'dumb')
})

test('acquisition, write and asynchronous failures release all borrowed state', async () => {
  for (const failure of ['mode', 'write', 'close', 'error']) {
    const t = terminal()
    if (failure === 'mode') t.input.setRawMode = () => t.input.emit('error', Error('refused'))
    if (failure === 'write') t.output.write = () => { throw Error('broken') }
    const pending = detectColours(t)
    if (failure === 'close') t.input.emit('close')
    if (failure === 'error') t.output.emit('error', Error('broken'))
    const result = await pending
    const reasons = {mode: 'acquire-failed', write: 'failed/write.failed', close: 'stream-closed', error: 'stream-closed'}
    assert.equal(result.reasons.background, reasons[failure])
    assert.equal(result.possibleLateReply, failure !== 'mode')
    t.restored()
  }
  const t = terminal()
  t.input.setRawMode = () => { t.input.isRaw = true }
  const pending = hasDarkBackground(t)
  t.feed(bg)
  await assert.rejects(pending, /restore/)
  assert.deepEqual(t.input.eventNames(), [])
})

test('time spent subscribing cannot extend the common deadline', async () => {
  const t = terminal()
  const readings = [0, 0]
  const clock = {performance: {now: () => readings.shift() ?? 75}, setTimeout, clearTimeout}
  const samples = await readColours(t, 'both', 75, clock)
  assert.deepEqual(t.sent, [])
  assert.equal(samples.background.reason, 'timeout')
  t.restored()
})

test('a queued write can fail after timeout without stranding a listener or throwing', async () => {
  const t = terminal()
  let expire, complete
  const clock = {performance: {now: () => 0}, setTimeout(fn) { expire = fn }, clearTimeout() {}}
  t.output.write = (_, done) => { complete = done; return false }
  const pending = readColours(t, 'background', 75, clock)
  expire()
  assert.equal((await pending).background.possibleLateReply, true)
  const error = Error('disconnected')
  complete(error)
  t.output.emit('error', error)
  t.restored()
})

test('even a thrown mode reset leaves held keys and a pending prefix with the reader', async () => {
  const t = terminal()
  t.input.setRawMode = value => {
    if (!value) throw Error('mode reset')
    t.input.isRaw = value
  }
  const answer = detectColours(t)
  t.feed('A' + fg + bg + 'B\x1b')
  await assert.rejects(answer, error => error.errors[0].message === 'mode reset')
  t.input.isRaw = false
  assert.equal(t.restored(), 'AB\x1b')
})

test('listener registration cannot borrow the same input twice or bypass the deadline', async () => {
  const t = terminal()
  let nested
  t.input.once('newListener', () => { nested = detectColours(t) })
  const answer = detectColours(t)
  t.feed(fg + bg)
  assert.equal((await nested).reasons.background, 'busy')
  assert.equal((await answer).background, '#000000')
  t.restored()

  let now = 0
  t.output.on('newListener', event => {
    if (event === 'error' && t.output.listenerCount('error')) now = 75
  })
  const result = await readColours(t, 'both', 75, {performance: {now: () => now}, setTimeout, clearTimeout})
  assert.equal(result.foreground.reason, 'timeout')
  assert.equal(t.sent.length, 2)
  t.output.removeAllListeners('newListener')
  t.restored()
})

test('a failed registration cannot strand the input or its listeners', async () => {
  const t = terminal()
  t.output.once('newListener', () => { throw Error('registration failed') })
  assert.equal((await detectColours(t)).reasons.background, 'acquire-failed')
  t.restored()
  function refuse(event) {
    if (event === 'data') throw Error('reader unavailable')
  }
  t.input.on('newListener', refuse)
  assert.equal(await hasDarkBackground(t), false)
  t.input.off('newListener', refuse)
  assert.deepEqual(t.sent, [])
  t.restored()
  const next = hasDarkBackground(t)
  t.feed(bg)
  assert.equal(await next, true)
  t.restored()
})

test('reject a lost key even when a destroyed stream discards bytes without throwing', async () => {
  const t = terminal()
  const pending = detectColours(t)
  t.feed('A')
  t.input.unshift = () => false
  t.input.emit('close')
  await assert.rejects(pending, /restore/)
  t.restored()
})

test('failed timer cleanup cannot silently report success', async () => {
  const t = terminal()
  const clock = {performance: {now: () => 0}, setTimeout() {}, clearTimeout() { throw Error('disposal') }}
  const pending = readColours(t, 'background', 75, clock)
  t.feed(bg)
  await assert.rejects(pending, /release colour probe/)
  t.restored()
})
