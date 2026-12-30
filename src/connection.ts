// W1/W2 · C8.md, D7.3.md and D14.3.md E151. Both calls use the same passive selector.
// [LAW:one-way-deps] Selectors consume immutable views. A connection owns session lifetime,
// borrows the D8.2 dispatcher and LiveLayout, and leaves scheduling with the host.
import {openSession, type SessionSnapshot, type createSession} from './session.js'
import type {LiveLayout, Layout} from './layout.js'
import {catalogue} from './catalogue.js'
import type {DestinationCapture} from './layers.js'
import type {Query} from './replies.js'
import {captureTarget, reason, type Target, type Reasons} from './evidence.js'
import type {Dispatcher} from './dispatcher.js'
import {display, effect} from './decision.js'
import {writerGeometry, refineGeometry, selectGeometry, type Geometry, type GeometryWriter} from './geometry.js'
import {readDefaults} from './defaults.js'
import {fromCapture, type Advice, type Snapshot} from './snapshot.js'

type TerminalTarget = Target & {readonly output: GeometryWriter}
type Attachment = TerminalTarget | Readonly<{observed: DestinationCapture}>
export type TerminalView = Readonly<{
  session: SessionSnapshot
  geometry: Geometry
  layout?: Layout
  systemAppearance?: 'dark' | 'light' | 'unknown'
}>
export type CapabilityAnswer<T> = Readonly<{
  status: 'available' | 'unsupported' | 'denied' | 'unavailable-now' | 'unknown' | 'conflict'
  result: T
  reasons: Reasons<string>
}>
// Library-supplied selectors derive status and reasons. Extra host facts may change
// independently of session state, for example when a widget replaces a handler.
export type CapabilitySelector<T> = Readonly<{
  select(view: TerminalView): CapabilityAnswer<T>
  equal?(previous: CapabilityAnswer<T>, current: CapabilityAnswer<T>): boolean
  subscribeFacts?(changed: () => void): () => void
}>
export type ReadCapability = typeof readCapability
export type Connection = Readonly<{
  current(): TerminalView
  read<T>(select: CapabilitySelector<T>): CapabilityAnswer<T>
  subscribe<T>(select: CapabilitySelector<T>, notify: (value: CapabilityAnswer<T>) => void): () => void
  probe: ReturnType<typeof createSession>['probe']
  declare: ReturnType<typeof createSession>['declare']
  invalidate: ReturnType<typeof createSession>['invalidate']
  update(target: Attachment, systemAppearance?: TerminalView['systemAppearance']): void
  suspend(): void
  resume(target: Attachment): void
  close(): void
}>
export type ConnectTerminal = typeof connectTerminal
type ConnectionHost = Readonly<{
  dispatcher?: Dispatcher
  layout?: LiveLayout
  systemAppearance?: TerminalView['systemAppearance']
}>

type Status = CapabilityAnswer<unknown>['status']
function answer<T>(result: T, status: Status, rule: string): CapabilityAnswer<T> {
  return Object.freeze({result, status, reasons: Object.freeze([reason(rule)] as const)})
}

function eligibility(advice: Advice[keyof Advice]): Status {
  if (advice.reasons.some(r => r.rule === 'permission.denied' || r.rule === 'input.denied')) return 'denied'
  if (advice.support === 'unsupported' || advice.support === 'conflict') return advice.support
  if (advice.action.kind === 'use' || advice.action.kind === 'write') return 'available'
  const lead = advice.reasons[0].rule
  return lead.endsWith('.unknown') || lead === 'support.missing' || lead === 'motion.unconfirmed' ||
    lead === 'input.grant-required' ? 'unknown' : 'unavailable-now'
}

// [LAW:one-source-of-truth] The action includes the actual fallback. Support alone cannot describe it.
export function capability<K extends keyof Advice>(operation: K): CapabilitySelector<Advice[K]> {
  return {select({session}) {
    const result = session.check(operation)
    if (session.status !== 'attached') return answer(result, 'unavailable-now', 'session.' + session.status)
    if ((operation === 'input.raw' || operation === 'input.line') && result.action.kind !== 'use') {
      const mode = operation === 'input.raw' ? 'raw' : 'line'
      const checks = session.input.inputs?.checks.filter(c => c.mode !== 'nonterminal')
      if (checks?.length && checks.every(c => c[mode] === 'reader.denied' || c[mode] === 'input.change-denied')) {
        return answer(result, 'denied', checks[0]![mode])
      }
    }
    return Object.freeze({result, status: eligibility(result), reasons: result.reasons})
  }}
}

// [LAW:domain-language] This answers mode recognition and state. planMode separately evaluates acquisition.
export function modeCapability(mode: number, at = 0) {
  return {select({session}: TerminalView) {
    const reading = session.read({kind: 'mode', mode}, at)
    const value = reading?.reply.kind === 'mode' ? reading.reply.status : undefined
    if (session.status !== 'attached') return answer(value, 'unavailable-now', 'session.' + session.status)
    return answer(value, !value ? 'unknown' : value === 'unrecognised' ? 'unsupported' : 'available',
      'mode.' + (reading?.source ?? 'missing'))
  }}
}

export function geometryCapability(): CapabilitySelector<Geometry> {
  return {select({geometry, session}) {
    if (session.status !== 'attached') return answer(geometry, 'unavailable-now', 'session.' + session.status)
    const cells = geometry.cells
    if (cells.value) return answer(geometry, 'available', 'geometry.' + cells.source)
    const status = cells.reason === 'conflict' ? 'conflict' :
      cells.reason === 'inactive' || cells.reason === 'redirected' ? 'unavailable-now' : 'unknown'
    return answer(geometry, status, 'geometry.' + cells.reason)
  }}
}

export function linkProviderCapability(): CapabilitySelector<string | undefined> {
  return {select({session}) {
    if (session.status !== 'attached') return answer(undefined, 'unavailable-now', 'session.' + session.status)
    const name = session.input.receiver?.handlers?.hyperlink
    return answer(name, name ? 'available' : 'unknown', name ? 'widget.handler' : 'widget.unreported')
  }}
}

export function systemAppearanceCapability(): CapabilitySelector<NonNullable<TerminalView['systemAppearance']>> {
  return {select({systemAppearance = 'unknown'}) {
    return answer(systemAppearance, systemAppearance === 'unknown' ? 'unknown' : 'available', 'host.appearance')
  }}
}

export function defaultsCapability(at = 0): CapabilitySelector<ReturnType<typeof readDefaults>> {
  return {select({session}) {
    const result = readDefaults(session, at)
    if (session.status !== 'attached') return answer(result, 'unavailable-now', 'session.' + session.status)
    const {foreground, background} = result
    const missing = foreground.status === 'unknown' ? foreground : background.status === 'unknown' ? background : undefined
    return answer(result, missing ? 'unknown' : 'available', 'defaults.' + (missing?.reason ?? 'reported'))
  }}
}

// [LAW:domain-language] Answers are immutable data. A host with opaque values supplies its own comparison.
function sameData(a: unknown, b: unknown): boolean {
  if (Object.is(a, b)) return true
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return false
  const proto = Object.getPrototypeOf(a)
  if (proto !== Object.getPrototypeOf(b) || !(Array.isArray(a) || proto === null || proto === Object.prototype)) return false
  const keys = Object.keys(a)
  return keys.length === Object.keys(b).length && keys.every(k =>
    Object.hasOwn(b, k) && sameData(Reflect.get(a, k), Reflect.get(b, k)))
}

// [LAW:no-ambient-temporal-coupling] A widget's handler and dimensions may change on the same wire.
function sameAttachment(before: Snapshot, after: Snapshot) {
  function binding({input, displayIdentity}: Snapshot) {
    const {scope, output, receiver, inputs, path, build} = input
    const e = output.endpoint
    const readers = inputs?.checks.map(({endpoint: e}) => [e.platform, e.handle, e.display, e.process, e.transport])
    return [scope, displayIdentity?.identity, output.kind, output.isTTY, e?.platform, e?.handle, e?.display, e?.process, e?.transport,
      receiver?.handle, path, build, readers]
  }
  const was = before.input.inputs?.raw
  const now = after.input.inputs?.raw
  if (was?.kind === 'use' && now?.kind === 'use' && was.index !== now.index) return false
  return sameData(binding(before), binding(after))
}

function refusal(view: Snapshot, query: Query) {
  const {input} = view
  if (!display(input) || input.pager) return 'sink.noninteractive'
  if (query.kind === 'cursor') {
    const cursor = effect(input, 'cursor.query')
    if (cursor.blocked) return cursor.reasons[0].rule
  }
  const raw = view.check('input.raw').action
  if (raw.kind !== 'use') {
    // A widget can supply its own dispatcher without modelling a POSIX descriptor.
    if (!input.inputs && raw.cause === 'input.grant-required' && input.output.kind === 'browser') return
    return raw.cause
  }
  const reader = raw.binding
  if (reader.kind === 'declared') return
  if (reader.mode !== 'inherited') return 'input.acquisition-required'
  const from = input.inputs?.checks[reader.index]?.endpoint.display
  const to = input.output.endpoint?.display
  return from && to && from !== to ? 'input.unpaired' : undefined
}

export function readCapability<T>(target: TerminalTarget, selector: CapabilitySelector<T>): CapabilityAnswer<T> {
  const connection = connectTerminal(target)
  try { return connection.read(selector) } finally { connection.close() }
}

export function connectTerminal(target: TerminalTarget, host: ConnectionHost = {}): Connection {
  const {dispatcher, layout = dispatcher?.layout} = host
  if (dispatcher?.layout && dispatcher.layout !== layout) throw new Error('Dispatcher uses a different layout')
  let appearance = host.systemAppearance
  const rules = catalogue()
  function capture(next: Attachment) {
    const observed = 'observed' in next ? next.observed : undefined
    const {input, output} = 'observed' in next ? next.observed : captureTarget(next)
    const view = fromCapture(input, rules, observed?.report)
    return {view, geometry: layout ? undefined : writerGeometry(input, output)}
  }
  const initial = capture(target)
  const session = openSession(initial.view, dispatcher?.owner, rules, refusal)
  let grid = initial.geometry
  let closed = false
  function current(): TerminalView {
    const view = session.snapshot()
    const candidate = view.status === 'attached' && layout && layout.isCurrent(layout.current) ? layout.current : undefined
    const recipient = candidate?.geometry.recipient
    const expected = view.input.receiver?.handle ?? view.input.scope?.recipient
    const live = recipient && expected && recipient !== expected ? undefined : candidate
    const measured = live?.geometry ?? (view.status === 'attached' ? grid : undefined) ??
      selectGeometry(view, view.input.receiver || view.input.output.kind === 'browser' ? 'widget' : 'writer')
    return Object.freeze({session: view, geometry: refineGeometry(view, measured), ...(live && {layout: live}),
      ...(appearance && {systemAppearance: appearance})})
  }

  type Listener = {send: (view: TerminalView) => void; stop: () => void}
  const listeners = new Set<Listener>()
  let revision = 0
  function changed() {
    if (closed || !listeners.size) return
    const turn = ++revision
    const view = current()
    const errors = []
    for (const listener of [...listeners]) {
      if (closed || turn !== revision) break
      if (!listeners.has(listener)) continue
      try { listener.send(view) } catch (error) { errors.push(error) }
    }
    if (errors.length) throw new AggregateError(errors, 'Capability listener failed')
  }
  function subscribe<T>(selector: CapabilitySelector<T>, notify: (value: CapabilityAnswer<T>) => void) {
    if (closed) throw new Error('Connection closed')
    let previous: CapabilityAnswer<T> | undefined
    let release: (() => void) | undefined
    function stop() {
      if (listeners.delete(listener)) release?.()
    }
    const listener = {stop, send(view: TerminalView) {
      const turn = revision
      const next = selector.select(view)
      if (previous && (selector.equal ?? sameData)(previous, next)) return
      if (turn !== revision || !listeners.has(listener)) return
      previous = next
      notify(next)
    }}
    listeners.add(listener)
    try {
      release = selector.subscribeFacts?.(() => changed())
      if (closed) release?.()
      else listener.send(current())
    } catch (error) {
      stop()
      throw error
    }
    return stop
  }
  let last = layout?.current.geometry
  const detach = layout?.subscribe(next => {
    if (!dispatcher?.layout && last !== next.geometry) session.invalidate('resize')
    last = next.geometry
    changed()
  })
  function replace(next: Attachment, resume: boolean, preference = appearance) {
    let geometry: Geometry | undefined
    session.refresh(() => {
      const fresh = capture(next)
      geometry = fresh.geometry
      return fresh.view
    }, resume ? undefined : sameAttachment, retained => {
      // [LAW:no-ambient-temporal-coupling] A retiring writer can synchronously install a successor.
      const resized = retained && !sameData(geometry, grid)
      grid = geometry
      appearance = preference
      if (resized) session.invalidate('resize')
    })
  }
  return Object.freeze({current, subscribe,
    read<T>(selector: CapabilitySelector<T>) { return selector.select(current()) },
    async probe(query, options) {
      const result = await session.probe(query, options)
      if (result.applied) changed()
      return result
    },
    declare(reply, position) { session.declare(reply, position); changed() },
    invalidate(change) {
      if (change === 'resize') grid = undefined
      session.invalidate(change)
      changed()
    },
    update(next, preference = appearance) {
      if (session.snapshot().status !== 'attached') throw new Error('Update needs an active connection')
      replace(next, false, preference)
      changed()
    },
    suspend() { session.suspend(); changed() },
    resume(next) { replace(next, true); changed() },
    close() {
      if (closed) return
      closed = true
      session.close()
      detach?.()
      const errors = []
      for (const listener of listeners) {
        try { listener.stop() } catch (error) { errors.push(error) }
      }
      if (errors.length) throw new AggregateError(errors, 'Host subscription cleanup failed')
    }
  })
}
