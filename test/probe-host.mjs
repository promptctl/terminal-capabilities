import assert from 'node:assert/strict'
import {createCoordinator, createFramer} from 'terminal-capabilities'

// [LAW:verifiable-goals] A clock step and a write gate force each order independently.
export function fixture(raw, held = false) {
  let now = 0, claim
  const queue = new Set(), timers = new Map(), received = [], writes = []
  const state = {owned: true, paired: true, echo: false, paste: false, frameOpen: false,
    buffered: 'empty', history: 'ordered'}
  const keep = bytes => received.push(...bytes)
  const input = createFramer(frame => claim?.(frame) ?? false, keep)
  function send(bytes) {
    if (raw) {
      input.feed(bytes.subarray(0, 2))
      input.feed(bytes.subarray(2))
    } else if (state.paste || !claim?.(bytes)) keep(bytes)
  }
  const host = {
    now: () => now,
    inspect: () => ({...state, paste: state.paste || input.pasting,
      buffered: input.pending ? 'pending' : state.buffered}),
    schedule(deadline, expire) {
      timers.set(expire, deadline)
      return () => timers.delete(expire)
    },
    claim(offer) {
      assert.equal(claim, undefined)
      claim = offer
      return () => { claim = undefined; input.flush() }
    },
    write(query, begin, report) {
      const start = () => {
        queue.delete(start)
        if (!begin()) return
        writes.push(query)
        host.transmit(query, report)
      }
      if (held) queue.add(start)
      else start()
      return () => queue.delete(start)
    },
    transmit: (_query, report) => report('sent')
  }
  function advance(ms, fire = true) {
    now += ms
    if (fire) for (const [expire, at] of timers) if (at <= now) expire()
  }
  function clean() {
    assert.equal(claim, undefined)
    assert.equal(timers.size, 0)
    assert.equal(queue.size, 0)
    assert.equal(input.pending, 0)
  }
  return {coordinator: createCoordinator(host), state, host, send, advance, clean, writes,
    input, release: () => [...queue].forEach(start => start()), received: () => Buffer.from(received)}
}
