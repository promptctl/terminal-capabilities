import assert from 'node:assert/strict'
import test from 'node:test'
import {createFramer, frameLimit, matchReply, parseReply, replyKey} from 'terminal-capabilities'
import {record} from './records.mjs'

const fromHex = s => Buffer.from(s.replaceAll(' ', ''), 'hex')
const mode = {kind: 'mode', mode: 2004}
const answer = Buffer.from('\x1b[?2004;2$y')
const images = name => record('foundations/images/E35' + name + '.json').runs[name === 'a' ? 'direct' : 'tmux'].child.arms
const colour = record('foundations/colour/E36.json').runs
const ptys = record('evidence/E06.json').cases
const control = record('evidence/E07.json')

function stream(accept = () => true) {
  const kept = [], replies = []
  const framer = createFramer(frame => {
    const reply = parseReply(frame)
    if (!reply || !accept(reply, frame)) return false
    replies.push(reply)
    return true
  }, bytes => kept.push(...bytes))
  return {framer, replies, kept: () => Buffer.from(kept)}
}

function splits(bytes, expected, keep = Buffer.alloc(0)) {
  for (let i = 0; i <= bytes.length; i++) {
    const {framer, replies, kept} = stream()
    framer.feed(bytes.subarray(0, i))
    framer.feed(bytes.subarray(i))
    framer.flush()
    assert.deepEqual(replies, expected, 'split ' + i)
    assert.deepEqual(kept(), keep, 'input split ' + i)
  }
}

test('E06 and E07 • DA1 advertises the same codes across four paths and a fresh parser', () => {
  const attrs = {kind: 'attributes', codes: [1, 2]}
  assert.equal(ptys.length, 4)
  for (const {child, case: path} of ptys) {
    const response = name => fromHex(child.probes.find(p => p.name === name).reply_hex)
    splits(response('da1'), [attrs])
    const tmux = path === 'tmux' || path === 'tmux-inside-screen'
    splits(response('xtversion'), tmux ? [{kind: 'version', identity: 'tmux 3.8a'}] : [])
    for (const n of [2004, 2026, 2027]) splits(response('decrqm_' + n), tmux
      ? [{kind: 'mode', mode: n, status: n === 2027 ? 'unrecognised' : 'reset'}] : [])
  }
  splits(fromHex(control.probes[1].reply_hex), [attrs])
  splits(fromHex(control.probes.at(-1).reply_hex), [{kind: 'cursor', row: 1, column: 1}])
  splits(fromHex(control.cursorControl[1].reply_hex), [{kind: 'cursor', row: 1, column: 2}])
  const modes = control.pasteMode.map(p => fromHex(p.reply_hex))
  splits(Buffer.concat(modes), ['reset', 'set', 'reset'].map(status => ({...mode, status})))
})

test('five distinct statuses, silence, mode mismatch and malformed input', () => {
  for (const [n, status] of ['unrecognised', 'set', 'reset', 'permanent-set', 'permanent-reset'].entries()) {
    const frame = Buffer.from('\x1b[?2004;' + n + '$y')
    assert.deepEqual(matchReply(mode, frame), {kind: 'matched', key: 'mode/2004', reply: {...mode, status}})
    splits(frame, [{...mode, status}])
  }
  assert.equal(matchReply({...mode, mode: 2026}, answer).reason, 'different-query')
  for (const invalid of ['', '\x1b[?2004;5$y', '\x1b[?0002004;1$y', '\x1b[?2004;2$', '\x1b[?99999;1$y',
    '\x1b_Gi=73;O\x1b\\', '\x1bP>|X\x1b', '\x1b[0;1R', '\x1b[?1;;2c']) {
    const bytes = Buffer.from(invalid)
    assert.equal(matchReply(mode, bytes).reason, 'no-complete-reply')
    splits(bytes, [], bytes)
  }
  const adjacent = Buffer.from('\x1b[?1;2c\n')
  assert.equal(parseReply(adjacent), undefined)
  splits(adjacent, [{kind: 'attributes', codes: [1, 2]}], Buffer.from('\n'))
  assert.throws(() => replyKey({kind: 'image', id: 0}))
})

test('E35a/b • both arrival orders, a selected image, a missing file and an absent ack', () => {
  for (const name of ['a', 'b']) for (const arm of images(name)) {
    const cursor = {kind: 'cursor', row: 8, column: 1}
    const image = {kind: 'image', id: 73, ...arm.kind === 'missing'
      ? {result: 'error', code: 'EBADF'} : {result: 'ok', code: 'OK'}}
    const bytes = fromHex(arm.replies)
    splits(bytes, name === 'a' ? [image, cursor] : [cursor, image])
    const other = stream(r => replyKey(r) === 'image/74')
    other.framer.feed(bytes)
    assert.deepEqual(other.kept(), bytes)
    splits(Buffer.from('\x1b[8;1R'), [cursor])
  }
})

test('E36 • adjacent selectors retain precision and do not claim one another', () => {
  for (const run of Object.values(colour)) for (const step of run.child.steps) {
    const bytes = [10, 11].map(n => fromHex(step[n].reply))
    const rgb = [10, 11].map((selector, i) => ({kind: 'colour', selector,
      rgb: bytes[i].toString().split('rgb:')[1].split('\x1b')[0].split('/')}))
    splits(Buffer.concat(bytes), rgb)
    const owner = stream(r => replyKey(r) === 'colour/11')
    owner.framer.feed(Buffer.concat(bytes))
    assert.deepEqual(owner.kept(), bytes[0])
    assert.deepEqual(owner.replies, [rgb[1]])
  }
})

test('E31c • valid flags do not establish origin. Preserve mixed keys and reply-shaped paste', () => {
  const events = record('foundations/input/E31c.json').runs['direct-stale'].child.events
  const frame = fromHex(events.find(([, name]) => name === 'release')[2])
  const paste = Buffer.concat([Buffer.from('\x1b[200~'), frame, answer, Buffer.from('\x1b[201~')])
  const keep = Buffer.concat([Buffer.from([0, 255, 0xc3, 0xa9]), Buffer.from('\x1b[A'), paste, Buffer.from('NEXT\n')])
  splits(Buffer.concat([keep, frame]), [{kind: 'keyboard', flags: 0}], keep)
  const declined = stream(() => false)
  declined.framer.feed(frame)
  assert.deepEqual(declined.kept(), frame)
})

test('handoff drains a prefix once, and an oversized string cannot expose its contents as replies', () => {
  const owner = stream()
  owner.framer.feed(answer.subarray(0, -1))
  assert.equal(owner.framer.pending, answer.length - 1)
  owner.framer.flush()
  owner.framer.flush()
  owner.framer.feed(answer.subarray(-1))
  assert.deepEqual(owner.kept(), answer)
  const long = Buffer.concat([Buffer.from('\x1b]11;'), Buffer.alloc(frameLimit * 2, 97), answer, Buffer.from('\x1b\\')])
  for (const byte of long) {
    owner.framer.feed(Uint8Array.of(byte))
    assert.ok(owner.framer.pending <= frameLimit)
  }
  owner.framer.feed(answer)
  assert.deepEqual(owner.kept(), Buffer.concat([answer, long]))
  assert.deepEqual(owner.replies, [{...mode, status: 'reset'}])
})

test('a declining parser cannot mutate a frame before returning it to the host', () => {
  const returned = []
  const owner = createFramer(bytes => { bytes.fill(0); return false }, chunk => returned.push(...chunk))
  owner.feed(answer)
  assert.deepEqual(Buffer.from(returned), answer)
})

test('paste survives a claim change and retains its boundary across chunks', () => {
  const owner = stream()
  const opening = Buffer.from('\x1b[200~')
  const closing = Buffer.from('\x1b[201~')
  owner.framer.feed(opening)
  owner.framer.flush()
  assert.ok(owner.framer.pasting)
  owner.framer.feed(Buffer.concat([answer, closing.subarray(0, 3)]))
  owner.framer.feed(Buffer.concat([closing.subarray(3), answer]))
  assert.deepEqual(owner.kept(), Buffer.concat([opening, answer, closing]))
  assert.deepEqual(owner.replies, [{...mode, status: 'reset'}])
})
