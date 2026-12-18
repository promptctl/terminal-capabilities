import {sameScope, type Scope} from './evidence.js'
import {readPalette, type PaletteEntry, type PaletteTrial} from './palette.js'
import type {SessionSnapshot} from './session.js'
import {planAppearance, type SavedAppearance} from './surfaces.js'

// [LAW:domain-language] The host retains its encoder, desired value and any saved decoration.
type Decoration = 'title.set' | 'cursor.shape' | 'cursor.colour'
type Subject = Readonly<{operation: Decoration} | {operation: 'palette.set'; index: number}>
export type AppearanceRequest = Readonly<{
  scope: Scope
  ownership: 'exclusive' | 'inherited' | 'unknown'
} & ({operation: Decoration; saved?: SavedAppearance & {readonly value?: string}} |
  {operation: 'palette.set'; index: number; trial?: PaletteTrial})>

type Step = 'push' | 'set' | 'restore' | 'pop'
type End = 'released' | 'superseded' | 'uncertain' | 'failed' | 'declined'
type Phase = Step | 'held' | End
export type AppearanceWrite = Readonly<{
  kind: Step
  subject: Subject
  original?: PaletteEntry
  savedValue?: string
  report(result: 'written' | 'not-written' | 'unknown'): boolean
}>
export type AppearanceHandoff = Readonly<{
  scope: Scope
  subject: Subject
  reason: 'superseded' | 'uncertain' | 'failed'
  outstanding: 'pop' | 'restore'
  original?: PaletteEntry
  savedValue?: string
}>

type Claim = {
  subject: Subject
  stack: boolean
  retire(reason: 'superseded' | 'uncertain'): void
}

// [LAW:single-enforcer] The same immutable subject selects the strategy and reserves the surface.
function strategy(view: SessionSnapshot, request: AppearanceRequest) {
  const {operation} = request
  if (operation === 'palette.set') {
    const {index, trial} = request
    return {subject: Object.freeze({operation, index}), action: readPalette(view, index, trial).action}
  }
  const {saved} = request
  const action = planAppearance(view.input, operation, saved).action
  // [LAW:effects-at-boundaries] A string may be the value itself or a key into the host's store.
  const savedValue = action.kind === 'restore' ? saved?.value : undefined
  if (savedValue !== undefined && typeof savedValue !== 'string') throw new TypeError('Invalid saved value')
  return {subject: Object.freeze({operation}), action, savedValue}
}

// [LAW:single-enforcer] A palette stack saves all entries. An explicit restore touches just one.
function overlaps(left: Subject, right: Subject, whole: boolean) {
  return left.operation === 'palette.set' && right.operation === 'palette.set'
    ? whole || left.index === right.index : left.operation === right.operation
}

export function appearance(view: () => SessionSnapshot, expire: (index?: number) => void) {
  const active = new Set<Claim>()
  const unresolved = new Set<AppearanceHandoff>()
  let revision = 0

  function acquire(request: AppearanceRequest) {
    const start = revision
    const before = view()
    const {scope} = before.input
    const {ownership} = request
    const skip = (cause: string) => Object.freeze({kind: 'skip', cause} as const)
    if (before.status !== 'attached' || !scope || !sameScope(scope, request.scope)) return skip('appearance.scope')
    if (ownership !== 'exclusive') return skip(ownership === 'inherited' ? 'appearance.inherited' : 'appearance.ownership')
    const selection = strategy(before, request)
    const {subject, action} = selection
    if (action.kind === 'skip') return skip(action.cause)
    const stack = action.kind === 'stack'
    const original = 'original' in action ? action.original : undefined
    if (start !== revision) return skip('appearance.stale')
    for (const item of active) {
      if (overlaps(subject, item.subject, stack || item.stack)) return skip('appearance.busy')
    }
    for (const item of unresolved) {
      if (sameScope(scope, item.scope) && overlaps(subject, item.subject, stack || item.outstanding === 'pop')) {
        return skip('appearance.unresolved')
      }
    }

    // [LAW:types-are-the-program] A confirmed save creates the pop obligation before set.
    let phase: Phase = stack ? 'push' : 'set'
    let pending: AppearanceWrite | undefined
    let releasing = false
    const cleanup = stack ? 'pop' : 'restore'
    const attachment = scope
    const saved = original ? {original} : 'savedValue' in selection && selection.savedValue !== undefined
      ? {savedValue: selection.savedValue} : {}
    const claim: Claim = {subject, stack, retire}
    active.add(claim)

    function end(reason: End) {
      active.delete(claim)
      phase = reason
      pending = undefined
    }

    function retire(reason: 'superseded' | 'uncertain' | 'failed') {
      if (!active.has(claim)) return
      const acquired = phase === 'held' || phase === cleanup || (stack && phase === 'set')
      // [LAW:no-silent-failure] An unconfirmed write may already be on the wire.
      if ((acquired || pending) && (reason !== 'superseded' || stack || pending)) {
        unresolved.add(Object.freeze({scope: attachment, subject, reason, outstanding: cleanup, ...saved}))
      }
      end(reason)
    }

    function release() {
      releasing = true
      if (!pending) {
        if (phase === 'held' || (stack && phase === 'set')) phase = cleanup
        else if (phase === 'set' || phase === 'push') end('released')
      }
    }

    function invalidate(all: boolean) {
      if (subject.operation === 'palette.set') {
        revision++
        expire(all ? undefined : subject.index)
      }
    }

    // [LAW:no-ambient-temporal-coupling] Only the outstanding instruction can confirm its effect.
    function next(): AppearanceWrite | undefined {
      if (pending || !(phase === 'push' || phase === 'set' || phase === 'pop' || phase === 'restore')) return
      const kind = phase
      const write: AppearanceWrite = Object.freeze({kind, subject, ...(kind === 'restore' && saved),
        report(result: 'written' | 'not-written' | 'unknown') {
          if (pending !== write) return false
          if (result !== 'written' && result !== 'not-written' && result !== 'unknown') throw new TypeError('Invalid write result')
          if (result === 'unknown') {
            retire('uncertain')
          } else {
            pending = undefined
            if (kind === 'pop' || kind === 'restore') {
              if (result === 'written') end('released')
              else retire('failed')
            } else if (result === 'written') {
              phase = kind === 'push' ? 'set' : 'held'
            } else if (kind === 'set' && stack) {
              phase = 'pop'
            } else end('declined')
            if (releasing) release()
          }
          if (kind !== 'push' && result !== 'not-written') invalidate(kind === 'pop')
          return true
        }})
      pending = write
      return write
    }

    return Object.freeze({kind: 'change', next, release, status: () => phase,
      changed(reason: 'superseded' | 'uncertain') {
        if (!active.has(claim)) return
        retire(reason)
        invalidate(stack)
      }} as const)
  }

  function changed(index?: number) {
    revision++
    for (const item of active) {
      if (item.subject.operation === 'palette.set' && (item.stack || index === undefined ||
        item.subject.index === index)) item.retire('uncertain')
    }
  }

  function leave() {
    revision++
    for (const item of active) item.retire('uncertain')
  }

  // [LAW:no-ambient-temporal-coupling] Resolve only the receipt that the successor reconciled.
  function resolved(item: AppearanceHandoff) {
    if (!unresolved.delete(item)) return false
    const scope = view().input.scope
    if (scope && sameScope(scope, item.scope) && item.subject.operation === 'palette.set') {
      revision++
      expire(item.outstanding === 'pop' ? undefined : item.subject.index)
    }
    return true
  }

  // A synchronous host getter may replace the sampled value while its strategy is being selected.
  return {observed() { revision++ }, api: Object.freeze({acquire, resolved, handoff: () => Object.freeze([...unresolved])}), changed, leave}
}
