import type {Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {snapshot, fromCapture, releaseInput, type Snapshot} from './snapshot.js'
import {statuses, copyRGB, copyCapability, copyWindow, replyKey, type Reply, type Query} from './replies.js'
import {copySizes, type Geometry, type GeometrySample} from './geometry.js'
import {measuresGrid, type createCoordinator, type ProbeOptions, type ProbeResult, type ReplyTiming} from './coordinator.js'
import {effect, probeRefusal} from './decision.js'
import {appearance} from './appearance.js'
import {readTheme, type ThemeSurface} from './theme.js'
import {queryResponder} from './routes.js'

type InputOwner = ReturnType<typeof createCoordinator> & {readonly geometry?: Geometry | undefined}
type Source = import('./links.js').DisplayIdentity['source']
// [LAW:types-are-the-program] Each reading identifies one subject and a source within that attachment.
type Reading = Readonly<{sequence: number; at: number; generation: number; source: Source; reply: Reply
  responder?: number; timing?: ReplyTiming}>
type Status = 'attached' | 'suspended' | 'detached' | 'closed'
type Change = 'resize' | 'output' | 'theme' | Readonly<{mode: number}> | Readonly<{palette: number}>
export type SessionSnapshot = Snapshot & Readonly<{
  generation: number
  attachmentId: symbol
  observationSequence: number
  status: Status
  read(query: Query, at?: number): Reading | undefined
  readUnbound(query: UnboundQuery, at?: number): Reading | undefined
  sizes(at?: number): ReturnType<typeof copySizes>
}>

// [LAW:parse-dont-validate] Copy caller-owned lists and keep only fields belonging to the observation.
function copy(reply: Reply): Reply {
  const positive = (v: number) => Number.isSafeInteger(v) && v > 0
  const {kind} = reply
  switch (kind) {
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
    case 'attributes': {
      const {codes} = reply
      if (!Array.isArray(codes)) break
      const values = [...codes]
      if (!values.length || !values.every(n => positive(n) || n === 0)) break
      return Object.freeze({kind, codes: Object.freeze(values)})
    }
    case 'mode': {
      const {mode, status} = reply
      if (!statuses.includes(status)) break
      return Object.freeze({kind, mode, status})
    }
    case 'keyboard': {
      const {flags} = reply
      if (!(positive(flags) || flags === 0)) break
      return Object.freeze({kind, flags})
    }
    case 'cursor': {
      const {row, column} = reply
      if (!positive(row) || !positive(column)) break
      return Object.freeze({kind, row, column})
    }
    case 'colour': return Object.freeze({kind, selector: reply.selector, rgb: copyRGB(reply.rgb)})
    case 'palette': return Object.freeze({kind, index: reply.index, rgb: copyRGB(reply.rgb)})
    case 'image': {
      const {code, id, result} = reply
      if (typeof code !== 'string' || !(result === 'ok' && code === 'OK' ||
        result === 'error' && /^E[A-Z0-9_]+$/.test(code))) break
      return Object.freeze({kind, id, result, code})
    }
  }
  throw new TypeError('Invalid terminal observation')
}

// [LAW:one-source-of-truth] A writer-only observation must neither replace nor cancel an attributed one.
function slot(query: Query, at: number, responder?: number) {
  const scope = (query.kind === 'version' || query.kind === 'capability' || query.kind === 'colour' ||
    query.kind === 'window' || query.kind === 'palette') && responder !== undefined ? 'responder:' : ''
  return scope + at + ':' + replyKey(query)
}

type UnboundQuery = Extract<Query, {kind: 'capability' | 'colour' | 'palette' | 'window'}> | {kind: 'version'}

type Position = number | Readonly<{responder: number}>

export function createSession(target: Target, owner?: InputOwner, rules = catalogue()) {
  const {refresh: _refresh, ...session} = openSession(snapshot(target, rules), owner, rules)
  return Object.freeze(session)
}

// [LAW:one-way-deps] The connection can constrain a probe before it joins a shared exchange.
export function openSession(initial: Snapshot, owner: InputOwner | undefined, rules: ReturnType<typeof catalogue>,
  refusalFor?: (view: Snapshot, query: Query) => string | undefined) {
  let base = initial
  let generation = base.input.scope?.generation ?? 0
  // [LAW:domain-language] Releasing input changes the capture, but leaves the output attached.
  let attachmentId = Symbol()
  // [LAW:domain-language] Sharing an input stream does not identify a common recipient.
  let subject = base.input.scope ?? Symbol()
  let status: Status = 'attached'
  let grid = owner?.geometry
  function syncGrid() {
    if (grid === owner?.geometry) return
    grid = owner?.geometry
    invalidate('resize')
  }
  let sequence = 0
  const readings = new Map<string, Reading>()
  const sizes = new Map<number, ReturnType<typeof copySizes>>()
  type Interest = {query: Query; at: number; key: string; order?: number; retire?: () => void}
  const pending = new Set<Interest>()

  function retireWhere(affected: (entry: Interest) => boolean) {
    for (const entry of [...pending]) {
      if (!affected(entry)) continue
      pending.delete(entry)
      entry.retire?.()
    }
  }

  // [LAW:no-ambient-temporal-coupling] An earlier render keeps the exact set it saw.
  function view(): SessionSnapshot {
    syncGrid()
    const retained = new Map(readings)
    const grids = new Map(sizes)
    // [LAW:domain-language] A writer slot and an ordered reply alone cannot identify the display.
    const {input} = base
    const {path} = input
    const attachment = {generation, status, attachmentId, observationSequence: sequence}
    const end = path === 'direct' ? 0 : typeof path === 'object' && 'hops' in path && path.end === 'display'
      ? path.hops.length : undefined
    const version = end === undefined ? undefined : retained.get(slot({kind: 'version'}, end, end))
    const identity = version?.reply.kind === 'version'
      ? {at: version.at, source: version.source, identity: version.reply.identity} : undefined
    // [LAW:domain-language] An intermediary can report its own template without speaking for the display.
    const current = end === undefined || !retained.size ? base : fromCapture(input, rules, identity, name => {
      const answer = retained.get(slot({kind: 'capability', name}, end, end))
      return answer?.reply.kind === 'capability' ? answer.reply : undefined
    })
    const result = {...current, ...attachment,
      sizes: (at = 0) => grids.get(at) ?? copySizes([]),
      readUnbound: (query: UnboundQuery, at = 0) => retained.get(slot(query, at)),
      read: (query: Query, at = 0) => retained.get(slot(query, at, at)) ?? retained.get(slot(query, at))}
    Object.defineProperty(result, 'input', {value: input, enumerable: false})
    return Object.freeze(result)
  }

  function checkHop(at: number) {
    const path = base.input.path
    const maximum = typeof path === 'object' && 'hops' in path ? path.hops.length : 0
    if (status !== 'attached' || !Number.isSafeInteger(at) || at < 0 || at > maximum) {
      throw new RangeError('Observation needs an attached subject')
    }
  }

  // [LAW:single-enforcer] A declared answer point constrains live and saved responder claims alike.
  function boundResponder(request: Query, explicit?: number) {
    const known = request.kind === 'cursor' ? queryResponder(base.input, 'cursor.query')
      : request.kind === 'palette' ? queryResponder(base.input, 'palette.query') : undefined
    if (known !== undefined && explicit !== undefined && known !== explicit) throw new RangeError('Contradictory responder')
    return explicit ?? known
  }

  function remember(reply: Reply, source: Source, position: Position, timing?: ReplyTiming) {
    syncGrid()
    const initial = base
    const at = typeof position === 'number' ? position : position.responder
    checkHop(at)
    const saved = copy(reply)
    if (initial !== base) throw new Error('Session changed during observation')
    const responder = typeof position === 'number' ? undefined : boundResponder(saved, at)
    const key = slot(saved, at, responder)
    // [LAW:no-ambient-temporal-coupling] Commit before invoking cleanup that can change the attachment.
    if (saved.kind === 'palette') changes.observed()
    // [LAW:no-ambient-temporal-coupling] Compare successive observations even across an empty snapshot.
    const reading = {at, generation, source, reply: saved, sequence: ++sequence,
      ...(timing && {timing}), ...(responder !== undefined && {responder})}
    Object.defineProperty(reading, 'sequence', {enumerable: false})
    readings.set(key, Object.freeze(reading))
    if (source !== 'probe') retireWhere(entry => entry.key === key)
  }

  function refusal(view: Snapshot, request: Query) {
    const permission = request.kind === 'palette' ? effect(view.input, 'palette.query') : undefined
    return status !== 'attached' ? status : probeRefusal(view.input) ?? refusalFor?.(view, request) ??
      (permission?.blocked ? permission.reasons[0].rule : undefined)
  }

  async function probe(query: Query, options?: ProbeOptions & {readonly responder?: number}) {
    // [LAW:no-ambient-temporal-coupling] A new writer cannot discharge an earlier reader's unanswered query.
    syncGrid()
    const initial = base
    const request = Object.freeze({...query})
    const denied = refusal(initial, request)
    if (denied || !owner) {
      const key = replyKey(request)
      const outcome: ProbeResult = Object.freeze({kind: 'skipped', key, reason: denied ?? 'no-owner',
        possibleLateReply: owner?.unresolved().includes(key) ?? false})
      return Object.freeze({outcome, applied: false, snapshot: view()})
    }
    // [LAW:no-ambient-temporal-coupling] Retirement can happen after acceptance but before this continuation.
    // [LAW:domain-language] The observation point defaults to the writer. Only a declared path identifies a responder.
    const responder = boundResponder(request, options?.responder)
    if (initial !== base) throw new Error('Session changed during probe')
    const at = responder ?? 0
    checkHop(at)
    const entry: Interest = {query: request, at, key: slot(request, at, responder)}
    pending.add(entry)
    try {
      const outcome = await owner.subscribe(entry.query, options, subject, (retire, order) => {
        entry.order = order
        entry.retire = retire
        return pending.has(entry)
      }, responder)
      syncGrid()
      const applied = pending.has(entry) && outcome.kind === 'reply' && outcome.origin === 'ordered'
      if (applied) {
        remember(outcome.reply, 'probe', responder === undefined ? at : {responder}, outcome.timing)
        // [LAW:no-ambient-temporal-coupling] Host cleanup may finish a later exchange before this continuation.
        const order = entry.order
        if (order !== undefined) retireWhere(earlier => earlier.key === entry.key &&
          earlier.order !== undefined && earlier.order < order)
      }
      return Object.freeze({outcome, applied, snapshot: view()})
    } finally {
      pending.delete(entry)
    }
  }

  // [LAW:single-enforcer] Readings and pending requests expire under the same change predicate.
  function expire(change: Change, at?: number) {
    const affects = (q: Query, hop: number) => (at === undefined || hop === at) &&
      (change === 'resize' ? measuresGrid(q.kind)
        : change === 'output' ? q.kind === 'cursor'
          : change === 'theme' ? q.kind === 'colour' || q.kind === 'palette'
            : 'palette' in change ? q.kind === 'palette' && q.index === change.palette
              : q.kind === 'mode' && q.mode === change.mode)
    for (const [key, reading] of readings) if (affects(reading.reply, reading.at)) readings.delete(key)
    retireWhere(entry => affects(entry.query, entry.at))
  }

  // [LAW:no-ambient-temporal-coupling] A synchronous reply can leave the coordinator before probe commits it.
  // The initiating renderer owns completion. Other renderers observe the existing interest.
  async function refineTheme(surface: ThemeSurface, options?: ProbeOptions) {
    const initial = base
    // [LAW:composability] A host may expose its scope and cancellation options through getters.
    const {responder, reverse = false, transparent = false} = surface
    const {timeoutMs, signal} = options ?? {}
    if (initial !== base) throw new Error('Session changed during theme selection')
    const profile = readTheme(view(), {responder, reverse, transparent})
    if (!('query' in profile)) {
      return Object.freeze({kind: profile.variant === 'neutral' ? 'unavailable' : 'current'} as const)
    }
    const key = slot(profile.query, responder, responder)
    for (const entry of pending) {
      if (entry.key === key) return Object.freeze({kind: 'pending'} as const)
    }
    const {outcome, applied} = await probe(profile.query, {responder,
      ...(timeoutMs !== undefined && {timeoutMs}), ...(signal !== undefined && {signal})})
    return Object.freeze({kind: 'probe', outcome, applied} as const)
  }

  // [LAW:single-enforcer] Retire observers on our own writes without revoking our own claim.
  const changes = appearance(view, index => expire(index === undefined ? 'theme' : {palette: index}))

  function invalidate(change: Change | Readonly<{theme: number}>) {
    if (typeof change === 'object' && 'theme' in change) {
      const at = change.theme
      checkHop(at)
      const path = base.input.path
      const end = typeof path === 'object' && 'hops' in path ? path.hops.length : 0
      if (end === at) changes.changed()
      return expire('theme', at)
    }
    if (change === 'theme') changes.changed()
    if (typeof change === 'object' && 'palette' in change) changes.changed(change.palette)
    if (change === 'resize') sizes.clear()
    expire(change)
  }

  function resize(samples: readonly GeometrySample[], at = 0) {
    checkHop(at)
    syncGrid()
    sizes.set(at, copySizes(samples))
    expire('resize', at)
  }

  // [LAW:domain-language] A renderer can release its claims. Only the input owner can clear late-reply risk.
  function leave(next: Exclude<Status, 'attached'>) {
    if (status === 'closed') return
    status = next
    changes.leave()
    readings.clear()
    sizes.clear()
    base = next === 'suspended' ? releaseInput(base, rules) : snapshot({output: {}, inputs: []}, rules)
    retireWhere(() => true)
  }

  // [LAW:no-ambient-temporal-coupling] Same-size replacement still needs a fresh generation.
  function attach(next: () => Snapshot, compatible?: (before: Snapshot, after: Snapshot) => boolean,
    commit?: (retained: boolean) => void) {
    if (status === 'closed') throw new Error('Session is closed')
    const previous = base
    const fresh = next()
    // [LAW:no-ambient-temporal-coupling] A host getter can release or replace the attachment during capture.
    if (base !== previous) throw new Error('Session changed during attachment')
    if (status === 'attached' && compatible?.(previous, fresh)) {
      base = fresh
      commit?.(true)
      if (base === fresh) retireWhere(entry => !!refusal(fresh, entry.query))
      return
    }
    const nextGeneration = fresh.input.scope?.generation ?? generation + 1
    if (!Number.isSafeInteger(nextGeneration) || nextGeneration <= generation) throw new RangeError('Attachment needs a fresh generation')
    changes.leave()
    readings.clear()
    sizes.clear()
    attachmentId = Symbol()
    generation = nextGeneration
    base = fresh
    subject = fresh.input.scope ?? Symbol()
    status = 'attached'
    commit?.(false)
    retireWhere(() => true)
  }
  return Object.freeze({snapshot: view, appearance: changes.api, probe, refineTheme, invalidate, resize,
    attach(next: Target) { attach(() => snapshot(next, rules)) },
    refresh: attach,
    declare(reply: Reply, position: Position = 0) { remember(reply, 'declared', position) },
    inject(reply: Reply, position: Position = 0) { remember(reply, 'injected', position) },
    suspend() { if (status === 'attached') leave('suspended') },
    resume() { if (status === 'suspended') status = 'attached' },
    detach() { leave('detached') }, close() { leave('closed') }})
}
