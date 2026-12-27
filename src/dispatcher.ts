import {createCoordinator, type ProbeHost} from './coordinator.js'
import {createFramer, type Offer, type Release} from './framer.js'
import type {LiveLayout} from './layout.js'

export type DispatchHost = Omit<ProbeHost, 'claim'> & Readonly<{
  release: Release
  layout?: LiveLayout
}>
export type Dispatcher = ReturnType<typeof createDispatcher>

// [LAW:single-enforcer] One framer follows the physical reader, including unclaimed intervals.
export function createDispatcher(host: DispatchHost) {
  let release: DispatchHost['release'] = (bytes, event) => host.release(bytes, event)
  let offer: Offer | undefined
  let closed = false
  const input = createFramer(frame => {
    refresh()
    return offer?.(frame) ?? false
  }, (bytes, event) => {
    const pasted = (event === 'focus-gained' || event === 'focus-lost') && host.inspect().paste
    release(bytes, pasted ? undefined : event)
  })
  const queue: Uint8Array[] = []
  let reading = false
  function inspect() {
    // [LAW:effects-at-boundaries] A host may expose live readiness through prototype getters.
    const {paired, owned, echo, frameOpen, paste, history, buffered, writable, cursor} = host.inspect()
    refresh()
    return {paired, owned: owned && !closed, echo, frameOpen, history, paste: paste || input.pasting,
      ...(writable !== undefined && {writable}), ...(cursor !== undefined && {cursor}),
      buffered: reading || input.pending ? 'pending' as const : buffered}
  }
  const coordinator = createCoordinator({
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
  function geometry() {
    const view = layout?.current
    return view && layout!.isCurrent(view) ? view.geometry : undefined
  }
  let grid = geometry()
  function refresh() {
    const current = geometry()
    if (grid === current) return
    grid = current
    coordinator.retireGrid()
  }
  // [LAW:no-ambient-temporal-coupling] Earlier listeners can request the new grid before
  // our resize notification. Reconcile before even joining an existing exchange.
  function subscribe(...args: Parameters<typeof coordinator.subscribe>) {
    refresh()
    return coordinator.subscribe(...args)
  }
  const owner = Object.freeze({...coordinator, get geometry() { return geometry() }, subscribe,
    probe: (...args: Parameters<typeof coordinator.probe>) => subscribe(...args)})
  const detach = layout?.subscribe(refresh)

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
        if (closed) {
          input.flush()
          release(next)
        } else {
          refresh()
          input.feed(next)
        }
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
    detach?.()
    owner.close()
    if (!reading) input.flush()
  }
  return Object.freeze({owner, layout, inspect, feed, flush: input.flush, handoff, close,
    get pending() { return input.pending }, get pasting() { return input.pasting }})
}
