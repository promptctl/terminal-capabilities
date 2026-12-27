import {sameScope, type Scope} from './evidence.js'
import type {Offer} from './framer.js'
import {parseReply, replyKey, type Query, type Reply} from './replies.js'

type Cleanup = () => void
export type Readiness = Readonly<{
  writable?: boolean
  paired: boolean
  owned: boolean
  echo: boolean
  paste: boolean
  frameOpen: boolean
  buffered: 'empty' | 'pending' | 'unknown'
  history: 'ordered' | 'uncertain'
  cursor?: 'ambiguous' | 'exclusive'
}>
export type ProbeHost = Readonly<{
  now(): number
  schedule(deadline: number, expire: Cleanup): Cleanup
  inspect(): Readiness
  claim(offer: Offer): Cleanup
  write(query: Query, begin: () => boolean, report: (status: 'sent' | 'partial' | 'failed' | 'skipped') => void): Cleanup
}>
export type ProbeOptions = Readonly<{
  timeoutMs?: number
  signal?: {
    readonly aborted: boolean
    addEventListener(type: 'abort', listener: Cleanup): void
    removeEventListener(type: 'abort', listener: Cleanup): void
  }
}>
type Stop = 'timeout' | 'cancelled' | 'suspended' | 'closed' | 'retired'
export type ReplyTiming = Readonly<{sentAt: number; receivedAt: number}>
type Decision =
  | {kind: 'reply'; reply: Reply; origin: 'ordered' | 'uncertain'; timing: ReplyTiming}
  | {kind: 'skipped' | 'failed'; reason: string}
  | {kind: Stop}
export type ProbeResult = Readonly<Decision & {key: string; possibleLateReply: boolean; cleanupFailed?: true}>

type Subscriber = {deadline: number; finish: (result: ProbeResult) => void; cleanup: Cleanup[]}
// [LAW:domain-language] An unscoped attachment has its own identity. A bare probe has neither.
type Subject = Scope | symbol | undefined

export function measuresGrid(kind: Query['kind']) {
  return kind === 'cursor' || kind === 'window'
}

function sameSubject(a: Subject, b: Subject) {
  return typeof a === 'object' && typeof b === 'object' ? sameScope(a, b) : a === b
}

type Exchange = {
  kind: Query['kind']
  order: number
  key: string
  sentAt?: number
  responder: number | undefined
  subject: Subject
  joinable: boolean
  ordered: boolean
  subscribers: Set<Subscriber>
  cancel?: Cleanup
}

// [LAW:single-enforcer] Planning and the last synchronous check enforce the same host conditions.
export function obstacle(state: Readiness, query?: Query) {
  if (state.writable === false) return 'writer-unavailable'
  if (!state.paired) return 'unpaired'
  if (!state.owned) return 'not-owner'
  if (state.echo !== false) return 'echo'
  if (state.paste !== false) return 'paste'
  if (state.frameOpen !== false) return 'open-frame'
  if (state.buffered !== 'empty') return 'buffered-input'
  if (query?.kind === 'cursor' && state.cursor === 'ambiguous') return 'cursor-key-overlap'
  return undefined
}

// [LAW:no-ambient-temporal-coupling] A coordinator follows the physical input, across renderer lifetimes.
export function createCoordinator(host: ProbeHost) {
  return createCoordinatorUntil(host, Infinity)
}

// [LAW:single-enforcer] A short-lived owner can put one absolute limit on all its exchanges.
export function createCoordinatorUntil(host: ProbeHost, until: number) {
  const active = new Map<string, Exchange>()
  let nextOrder = 0
  const unresolved = new Set<string>()
  let state: 'open' | 'suspended' | 'closed' = 'open'
  let unclaim: Cleanup | undefined

  function live(exchange: Exchange) {
    return active.get(exchange.key) === exchange
  }

  // [LAW:single-enforcer] Remove ownership before invoking host cleanup, which can reenter synchronously.
  function remove(exchange: Exchange, decision: Decision, single?: Subscriber) {
    if (!live(exchange) || (single && !exchange.subscribers.has(single))) return
    const leaving = single ? [single] : [...exchange.subscribers]
    for (const user of leaving) exchange.subscribers.delete(user)
    // [LAW:no-ambient-temporal-coupling] A remaining subscriber may still need the pre-invalidation reply.
    if (decision.kind === 'retired') exchange.joinable = false
    const last = !exchange.subscribers.size
    const possibleLateReply = exchange.sentAt !== undefined && (decision.kind !== 'reply' || !exchange.ordered)
    if (last) {
      active.delete(exchange.key)
      if (possibleLateReply) unresolved.add(exchange.key)
    }
    // [LAW:no-silent-failure] A broken host disposer must not strand any other subscriber.
    const cleanup: Cleanup[] = []
    if (!active.size && unclaim) {
      cleanup.push(unclaim)
      unclaim = undefined
    }
    if (last && exchange.cancel) cleanup.push(exchange.cancel)
    for (const user of leaving) cleanup.push(...user.cleanup)
    return () => {
      let failed = false
      for (const dispose of cleanup) {
        try { dispose() } catch { failed = true }
      }
      const result = Object.freeze({...decision, key: exchange.key, possibleLateReply,
        ...(failed && {cleanupFailed: true as const})})
      for (const user of leaving) user.finish(result)
    }
  }

  function settle(exchange: Exchange, decision: Decision, single?: Subscriber) {
    remove(exchange, decision, single)?.()
  }

  // [LAW:no-ambient-temporal-coupling] Unclaim before any writer's disposer can feed the successor.
  function drain(leaving: Exchange[], kind: Stop) {
    const finish = leaving.map(exchange => remove(exchange, {kind}))
    for (const done of finish.reverse()) done?.()
  }

  function expire(exchange: Exchange) {
    const now = host.now()
    const due = [...exchange.subscribers].filter(user => user.deadline <= now)
    for (const user of due) settle(exchange, {kind: 'timeout'}, user)
    return {now, expired: due.length}
  }

  function offer(frame: Uint8Array): boolean {
    const reply = parseReply(frame)
    if (!reply) return false
    const exchange = active.get(replyKey(reply))
    if (!exchange) return false
    const {now: receivedAt} = expire(exchange)
    if (!live(exchange)) return false
    if (exchange.sentAt === undefined) {
      settle(exchange, {kind: 'skipped', reason: 'preexisting-reply'})
      return false
    }
    // [LAW:effects-at-boundaries] Finish reading host properties before committing an offer.
    const {owned, paired, paste, cursor, history} = host.inspect()
    if (!owned || !paired || paste || !live(exchange)) return false
    // [LAW:domain-language] A modified function key can look exactly like a position report.
    if (reply.kind === 'cursor' && cursor === 'ambiguous') return false
    exchange.ordered &&= history === 'ordered'
    const timing = Object.freeze({sentAt: exchange.sentAt, receivedAt})
    settle(exchange, {kind: 'reply', reply, timing, origin: exchange.ordered ? 'ordered' : 'uncertain'})
    return true
  }

  function launch(exchange: Exchange, query: Query) {
    // [LAW:effects-at-boundaries] The host calls begin immediately before committing bytes, after queueing.
    function begin() {
      // [LAW:no-ambient-temporal-coupling] Expiration runs disposers. Only commit a sample with no intervening cleanup.
      while (live(exchange) && exchange.sentAt === undefined) {
        const current = host.inspect()
        const reason = obstacle(current, query)
        const ordered = current.history === 'ordered'
        const {now, expired} = expire(exchange)
        if (expired) continue
        if (reason) settle(exchange, {kind: 'skipped', reason})
        if (!live(exchange) || exchange.sentAt !== undefined) return false
        exchange.ordered = ordered
        exchange.sentAt = now
        return true
      }
      return false
    }
    let failure = 'claim.failed'
    try {
      if (!unclaim) {
        const release = host.claim(offer)
        if (active.size) unclaim = release
        else release()
      }
      if (!live(exchange)) return
      failure = 'write.failed'
      const cancel = host.write(query, begin, status => {
        if (status === 'skipped' && exchange.sentAt === undefined) {
          settle(exchange, {kind: 'skipped', reason: 'host-declined'})
        } else if (status !== 'sent' || exchange.sentAt === undefined) {
          settle(exchange, {kind: 'failed', reason: 'write.' + status})
        }
      })
      if (live(exchange)) exchange.cancel = cancel
      else cancel()
    } catch {
      // [LAW:no-silent-failure] Distinguish registration from delivery without leaking raw host errors.
      settle(exchange, {kind: 'failed', reason: failure})
    }
  }

  function subscribe(request: Query, options: ProbeOptions = {}, subject?: Subject,
    register?: (retire: Cleanup, order: number) => boolean, responder?: number): Promise<ProbeResult> {
    const query = Object.freeze({...request})
    const key = replyKey(query)
    const {timeoutMs = 200, signal} = options
    if (!Number.isFinite(timeoutMs) || timeoutMs < 0) throw new RangeError('Invalid probe budget')
    const immediate = (decision: Decision) =>
      Promise.resolve(Object.freeze({...decision, key, possibleLateReply: unresolved.has(key)}))
    if (state !== 'open') return immediate({kind: state})
    if (signal?.aborted) return immediate({kind: 'cancelled'})
    if (!timeoutMs) return immediate({kind: 'timeout'})
    const prior = active.get(key)
    if (prior) expire(prior)
    if (unresolved.has(key)) return immediate({kind: 'skipped', reason: 'unresolved-reply'})
    const deadline = Math.min(until, host.now() + timeoutMs)
    const reason = active.has(key) ? undefined : obstacle(host.inspect(), query)
    // [LAW:no-ambient-temporal-coupling] Reserve only after callbacks. Inspection can close or start another exchange.
    if (signal?.aborted) return immediate({kind: 'cancelled'})
    if (state !== 'open') return immediate({kind: state})
    if (unresolved.has(key)) return immediate({kind: 'skipped', reason: 'unresolved-reply'})
    const existing = active.get(key)
    if (existing && (!existing.joinable || existing.responder !== responder || !sameSubject(existing.subject, subject))) {
      return immediate({kind: 'skipped', reason: 'prior-subject'})
    }
    if (!existing && reason) return immediate({kind: 'skipped', reason})
    const exchange: Exchange = existing ?? {key, kind: query.kind, subject, responder, order: ++nextOrder,
      joinable: true, ordered: false, subscribers: new Set()}
    active.set(key, exchange)
    return new Promise<ProbeResult>(finish => {
      const user: Subscriber = {deadline, finish, cleanup: []}
      exchange.subscribers.add(user)
      const abort = () => settle(exchange, {kind: 'cancelled'}, user)
      try {
        // [LAW:no-ambient-temporal-coupling] Host inspection may already have changed the subject.
        if (register && !register(() => settle(exchange, {kind: 'retired'}, user), exchange.order)) {
          settle(exchange, {kind: 'retired'}, user)
          return
        }
        if (signal) {
          signal.addEventListener('abort', abort)
          const remove = () => signal.removeEventListener('abort', abort)
          if (exchange.subscribers.has(user)) user.cleanup.push(remove)
          else remove()
        }
        const stop = host.schedule(deadline, () => settle(exchange, {kind: 'timeout'}, user))
        if (exchange.subscribers.has(user)) user.cleanup.push(stop)
        else stop()
      } catch {
        settle(exchange, {kind: 'failed', reason: 'scheduling'}, user)
      }
      if (!existing && live(exchange)) launch(exchange, query)
    })
  }

  function retire(kind: 'suspended' | 'closed' | 'retired' = 'retired') {
    if (state === 'closed') return
    if (kind !== 'retired') state = kind
    drain([...active.values()], kind)
  }

  function retireGrid() {
    drain([...active.values()].filter(e => measuresGrid(e.kind)), 'retired')
  }

  function boundary() {
    if (active.size) throw new Error('Retire active exchanges before certifying ordering')
    unresolved.clear()
  }
  function probe(request: Query, options?: ProbeOptions) {
    return subscribe(request, options)
  }
  return Object.freeze({probe, subscribe, retire, retireGrid, boundary, unresolved: () => Object.freeze([...unresolved]),
    suspend: () => retire('suspended'), close: () => retire('closed'),
    resume() { if (state === 'suspended') state = 'open' }})
}
