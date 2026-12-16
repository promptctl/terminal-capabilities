import type {Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {snapshot, withIdentity, releaseInput, type Snapshot} from './snapshot.js'
import {statuses, copyCapability, copyWindow, replyKey, type Reply, type Query} from './replies.js'
import {copySizes, type GeometrySample} from './geometry.js'
import type {createCoordinator, ProbeOptions, ProbeResult, ReplyTiming} from './coordinator.js'
import {tracePath} from './routes.js'

type InputOwner = ReturnType<typeof createCoordinator>
type Source = 'declared' | 'injected' | 'probe'
// [LAW:types-are-the-program] Each reading identifies one subject and a source within that attachment.
type Reading = Readonly<{at: number; generation: number; source: Source; reply: Reply
  responder?: number; timing?: ReplyTiming}>
type Status = 'attached' | 'suspended' | 'detached' | 'closed'
type Change = 'resize' | 'output' | 'theme' | Readonly<{mode: number}>
export type SessionSnapshot = Snapshot & Readonly<{
  generation: number
  status: Status
  read(query: Query, at?: number): Reading | undefined
  sizes(at?: number): ReturnType<typeof copySizes>
}>

// [LAW:parse-dont-validate] Copy caller-owned lists and keep only fields belonging to the observation.
function copy(reply: Reply): Reply {
  const positive = (v: number) => Number.isSafeInteger(v) && v > 0
  switch (reply.kind) {
    case 'window': {
      const saved = copyWindow(reply)
      if (saved) return saved
      break
    }
    case 'capability': {
      const saved = copyCapability(reply)
      if (saved) return saved
      break
    }
    case 'version': {
      const {identity} = reply
      if (typeof identity !== 'string' || !identity) break
      return Object.freeze({kind: 'version', identity})
    }
    case 'attributes':
      if (!Array.isArray(reply.codes) || !reply.codes.length || ![...reply.codes].every(n => positive(n) || n === 0)) break
      return Object.freeze({kind: reply.kind, codes: Object.freeze([...reply.codes])})
    case 'mode':
      if (!statuses.includes(reply.status)) break
      return Object.freeze({kind: reply.kind, mode: reply.mode, status: reply.status})
    case 'keyboard':
      if (!(positive(reply.flags) || reply.flags === 0)) break
      return Object.freeze({kind: reply.kind, flags: reply.flags})
    case 'cursor':
      if (!positive(reply.row) || !positive(reply.column)) break
      return Object.freeze({kind: reply.kind, row: reply.row, column: reply.column})
    case 'colour':
      if (!Array.isArray(reply.rgb) || reply.rgb.length !== 3 ||
        ![...reply.rgb].every(c => typeof c === 'string' && /^[0-9a-f]{1,4}$/i.test(c))) break
      return Object.freeze({kind: reply.kind, selector: reply.selector,
        rgb: Object.freeze([reply.rgb[0], reply.rgb[1], reply.rgb[2]] as const)})
    case 'image':
      if (typeof reply.code !== 'string' || !(reply.result === 'ok' && reply.code === 'OK' ||
        reply.result === 'error' && /^E[A-Z0-9_]+$/.test(reply.code))) break
      return Object.freeze({kind: reply.kind, id: reply.id, result: reply.result, code: reply.code})
  }
  throw new TypeError('Invalid terminal observation')
}

function slot(query: Query, at: number) {
  return at + ':' + replyKey(query)
}

type Position = number | Readonly<{responder: number}>

export function createSession(target: Target, owner?: InputOwner, rules = catalogue()) {
  let base = snapshot(target, rules)
  let generation = base.input.scope?.generation ?? 0
  // [LAW:domain-language] Sharing an input stream does not identify a common recipient.
  let subject = base.input.scope ?? Symbol()
  let status: Status = 'attached'
  const readings = new Map<string, Reading>()
  const sizes = new Map<number, ReturnType<typeof copySizes>>()
  type Interest = {query: Query; at: number; retire?: () => void}
  const pending = new Set<Interest>()

  function retireWhere(affected: (query: Query, at: number) => boolean) {
    for (const entry of [...pending]) if (affected(entry.query, entry.at)) {
      pending.delete(entry)
      entry.retire?.()
    }
  }

  // [LAW:no-ambient-temporal-coupling] An earlier render keeps the exact set it saw.
  function view(): SessionSnapshot {
    const retained = new Map(readings)
    const grids = new Map(sizes)
    // [LAW:domain-language] A writer slot and an ordered reply alone cannot identify the display.
    const {path} = base.input
    const end = path === 'direct' ? 0 : typeof path === 'object' && 'hops' in path && path.end === 'display'
      ? path.hops.length : undefined
    const version = end === undefined ? undefined : retained.get(slot({kind: 'version'}, end))
    const current = version?.reply.kind === 'version' && version.responder !== undefined
      ? withIdentity(base.input, rules, {at: version.at, source: version.source, identity: version.reply.identity})
      : base
    const result = {...current, generation, status,
      sizes: (at = 0) => grids.get(at) ?? copySizes([]),
      read: (query: Query, at = 0) => retained.get(slot(query, at))}
    Object.defineProperty(result, 'input', {value: base.input, enumerable: false})
    return Object.freeze(result)
  }

  function checkHop(at: number) {
    const path = base.input.path
    const maximum = typeof path === 'object' && 'hops' in path ? path.hops.length : 0
    if (status !== 'attached' || !Number.isSafeInteger(at) || at < 0 || at > maximum) {
      throw new RangeError('Observation needs an attached subject')
    }
  }

  function remember(reply: Reply, source: Source, at: number, timing?: ReplyTiming, responder?: number) {
    const initial = base
    const saved = copy(reply)
    if (initial !== base) throw new Error('Session changed during observation')
    checkHop(at)
    const key = slot(saved, at)
    // [LAW:no-ambient-temporal-coupling] Commit before invoking cleanup that can change the attachment.
    readings.set(key, Object.freeze({at, generation, source, reply: saved, ...(timing && {timing}),
      ...(responder !== undefined && {responder})}))
    if (source !== 'probe') retireWhere((query, position) => slot(query, position) === key)
  }

  async function probe(query: Query, options?: ProbeOptions & {readonly responder?: number}) {
    if (status !== 'attached' || !owner) {
      const outcome: ProbeResult = Object.freeze({kind: 'skipped', key: replyKey(query),
        reason: status === 'attached' ? 'no-owner' : status, possibleLateReply: false})
      return Object.freeze({outcome, applied: false, snapshot: view()})
    }
    // [LAW:no-ambient-temporal-coupling] Retirement can happen after acceptance but before this continuation.
    // [LAW:domain-language] The observation point defaults to the writer. Only a declared path identifies a responder.
    const route = query.kind === 'cursor' ? tracePath(base.input, 'cursor.query') : undefined
    const known = route?.outcome === 'answered' && typeof route.at === 'number' ? route.at : undefined
    const responder = options?.responder ?? known
    if (known !== undefined && known !== responder) throw new RangeError('Contradictory responder')
    const at = responder ?? 0
    checkHop(at)
    const entry: Interest = {query: Object.freeze({...query}), at}
    pending.add(entry)
    try {
      const outcome = await owner.subscribe(entry.query, options, subject, retire => {
        entry.retire = retire
        return pending.has(entry)
      }, responder)
      const applied = pending.has(entry) && outcome.kind === 'reply' && outcome.origin === 'ordered'
      if (applied) remember(outcome.reply, 'probe', at, outcome.timing, responder)
      return Object.freeze({outcome, applied, snapshot: view()})
    } finally {
      pending.delete(entry)
    }
  }

  // [LAW:single-enforcer] Readings and pending requests expire under the same change predicate.
  function expire(change: Change, at?: number) {
    const affects = (q: Query, hop: number) => (at === undefined || hop === at) &&
      (change === 'resize' ? q.kind === 'window' || q.kind === 'cursor'
        : change === 'output' ? q.kind === 'cursor'
          : change === 'theme' ? q.kind === 'colour' : q.kind === 'mode' && q.mode === change.mode)
    for (const [key, reading] of readings) if (affects(reading.reply, reading.at)) readings.delete(key)
    retireWhere(affects)
  }

  function invalidate(change: Change) {
    if (change === 'resize') sizes.clear()
    expire(change)
  }

  function resize(samples: readonly GeometrySample[], at = 0) {
    checkHop(at)
    sizes.set(at, copySizes(samples))
    expire('resize', at)
  }

  // [LAW:domain-language] A renderer can release its claims. Only the input owner can clear late-reply risk.
  function leave(next: Exclude<Status, 'attached'>) {
    if (status === 'closed') return
    status = next
    readings.clear()
    sizes.clear()
    base = next === 'suspended' ? releaseInput(base, rules) : snapshot({output: {}, inputs: []}, rules)
    retireWhere(() => true)
  }

  // [LAW:no-ambient-temporal-coupling] Same-size replacement still needs a fresh generation.
  function attach(next: Target) {
    if (status === 'closed') throw new Error('Session is closed')
    const previous = base
    const fresh = snapshot(next, rules)
    // [LAW:no-ambient-temporal-coupling] A host getter can release or replace the attachment during capture.
    if (base !== previous) throw new Error('Session changed during attachment')
    const nextGeneration = fresh.input.scope?.generation ?? generation + 1
    if (!Number.isSafeInteger(nextGeneration) || nextGeneration <= generation) throw new RangeError('Attachment needs a fresh generation')
    readings.clear()
    sizes.clear()
    generation = nextGeneration
    base = fresh
    subject = fresh.input.scope ?? Symbol()
    status = 'attached'
    retireWhere(() => true)
  }
  function save(source: 'declared' | 'injected', reply: Reply, position: Position) {
    if (typeof position === 'number') return remember(reply, source, position)
    const {responder} = position
    remember(reply, source, responder, undefined, responder)
  }
  return Object.freeze({snapshot: view, probe, invalidate, resize, attach,
    declare(reply: Reply, position: Position = 0) { save('declared', reply, position) },
    inject(reply: Reply, position: Position = 0) { save('injected', reply, position) },
    suspend() { if (status === 'attached') leave('suspended') },
    resume() { if (status === 'suspended') status = 'attached' },
    detach() { leave('detached') }, close() { leave('closed') }})
}
