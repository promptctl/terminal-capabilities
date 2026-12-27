import {createCoordinator, type ProbeHost} from './coordinator.js'
import {createFramer, type Offer} from './framer.js'
import type {LiveLayout} from './layout.js'

export type DispatchHost = Omit<ProbeHost, 'claim'> & Readonly<{
  release(bytes: Uint8Array): void
  layout?: LiveLayout
}>
export type Dispatcher = ReturnType<typeof createDispatcher>

// [LAW:single-enforcer] One framer follows the physical reader, including unclaimed intervals.
export function createDispatcher(host: DispatchHost) {
  let release: DispatchHost['release'] = bytes => host.release(bytes)
  let offer: Offer | undefined
  let closed = false
  const input = createFramer(frame => offer?.(frame) ?? false, bytes => release(bytes))
  const queue: Uint8Array[] = []
  let reading = false
  function inspect() {
    const state = host.inspect()
    return {...state, paste: state.paste || input.pasting,
      buffered: reading || input.pending ? 'pending' as const : state.buffered}
  }
  const owner = createCoordinator({
    now: () => host.now(),
    schedule: (deadline, expire) => host.schedule(deadline, expire),
    write: (query, begin, report) => host.write(query, begin, report),
    inspect,
    claim(accept) {
      offer = accept
      return () => { offer = undefined }
    }
  })
  const layout = host.layout
  const detach = layout?.subscribe(() => owner.retireQuery({kind:'cursor'}))

  // [LAW:no-ambient-temporal-coupling] A callback can synchronously supply more input.
  // Finish the original chunk before routing those bytes or permitting another write.
  function feed(bytes: Uint8Array) {
    if (reading) {
      queue.push(Uint8Array.from(bytes))
      return
    }
    reading = true
    try {
      let next: Uint8Array | undefined = bytes
      while (next) {
        if (closed) release(next)
        else input.feed(next)
        next = queue.shift()
      }
    } finally {
      reading = false
      if (closed) input.flush()
    }
  }
  function handoff(next: DispatchHost['release']) {
    if (closed) throw new Error('Dispatcher closed')
    release = next
    owner.retire()
  }
  function close() {
    if (closed) return
    closed = true
    owner.close()
    detach?.()
    if (!reading) input.flush()
  }
  return Object.freeze({owner, layout, inspect, feed, flush: input.flush, handoff, close,
    get pending() { return input.pending }, get pasting() { return input.pasting }})
}
