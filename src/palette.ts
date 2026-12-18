import {effect} from './decision.js'
import {copyScope, sameScope, type Capture, type Observation, type Scope} from './evidence.js'

import {copyRGB, paletteIndex, type RGB} from './replies.js'
import type {SessionSnapshot} from './session.js'

// [LAW:domain-language] Keep the entry's own precision, index and recipient through cleanup.
export type PaletteEntry = Readonly<{scope: Scope; index: number; rgb: RGB}>

function checkedIndex(index: number) {
  if (!paletteIndex(index)) throw new TypeError('Invalid palette index')
  return index
}

function copyEntry({scope, index, rgb}: PaletteEntry): PaletteEntry {
  return Object.freeze({scope: copyScope(scope), index: checkedIndex(index), rgb: copyRGB(rgb)})
}

// [LAW:effects-at-boundaries] E55 shows that reset can discard a custom entry. The caller owns finally.
export function planPalette(input: Capture, index: number, original?: PaletteEntry) {
  return decide(input, index, original)
}

function decide(input: Capture, index: number, original?: PaletteEntry, stackFailed = false) {
  checkedIndex(index)
  const saved = original === undefined ? undefined : copyEntry(original)
  const query = effect(input, 'palette.query')
  const set = effect(input, 'palette.set', {grant: 'palette.grant-required'})
  const reset = effect(input, 'palette.reset')
  const push = effect(input, 'palette.push')
  const pop = effect(input, 'palette.pop')
  const skip = (cause: string) => Object.freeze({kind: 'skip', cause} as const)
  function choose() {
    if (!set.usable) return skip(set.reasons[0].rule)
    if (saved && input.scope && sameScope(input.scope, saved.scope) && index === saved.index) {
      return Object.freeze({kind: 'restore', original: saved} as const)
    }
    if (!stackFailed && push.usable && pop.usable) return Object.freeze({kind: 'stack'} as const)
    return skip(saved ? 'palette.original-mismatch' : 'palette.no-rollback')
  }
  return Object.freeze({index, query, set, reset, push, pop, action: choose()})
}

// [LAW:domain-language] M18.4 uses a controlled write between push and pop, then repeats
// the change before explicitly restoring the baseline. All samples use the same channel widths.
export type PaletteTrial = Readonly<{
  scope: Scope; responder: number; index: number
  baseline: RGB; requested: RGB; changed: RGB; popped: RGB; preview: RGB; recovered: RGB
}>

function compare(trial: PaletteTrial) {
  const key = (entry: RGB) => copyRGB(entry).join('/').toLowerCase()
  const baseline = key(trial.baseline), requested = key(trial.requested)
  const changed = key(trial.changed), popped = key(trial.popped)
  const preview = key(trial.preview), recovered = key(trial.recovered)
  if (baseline === requested) return
  // [LAW:verifiable-goals] An unchanged starting value cannot demonstrate a rollback.
  const mutation = changed === requested
  return Object.freeze({mutation, stack: mutation ? popped === baseline : undefined,
    restore: preview === requested ? recovered === baseline : undefined})
}

// [LAW:single-enforcer] Evaluate each local measurement through the same route, conflict and
// permission checks as host evidence. Never put index-specific support on a shared capture.
export function readPalette(view: SessionSnapshot, index: number, trial?: PaletteTrial) {
  checkedIndex(index)
  const {input} = view
  const {scope} = input
  const {delivery} = effect(input, 'palette.query')
  const responder = delivery.outcome === 'delivered' && typeof delivery.at === 'number' ? delivery.at : undefined
  const reading = responder === undefined ? undefined : view.read({kind: 'palette', index}, responder)
  const current = reading?.reply.kind === 'palette' && reading.responder === responder ? reading : undefined
  const original = scope && current?.reply.kind === 'palette'
    ? copyEntry({index, scope, rgb: current.reply.rgb}) : undefined
  const measured = scope && trial && responder !== undefined && trial.index === index &&
    trial.responder === responder && sameScope(scope, trial.scope) ? compare(trial) : undefined
  const observations: Observation[] = [...input.observations]
  function support(operation: 'palette.query' | 'palette.set' | 'palette.push' | 'palette.pop', value: boolean) {
    if (scope) observations.push(Object.freeze({scope, operation, kind: 'support', value,
      when: 'before', source: 'measurement'}))
  }
  if (current) support('palette.query', true)
  if (measured) {
    support('palette.set', measured.mutation)
    if (measured.stack) {
      support('palette.push', true)
      support('palette.pop', true)
    }
  }
  const plan = decide({...input, observations}, index,
    measured && !measured.restore ? undefined : original, measured?.stack === false)
  return Object.freeze({...plan, original, current, measured, observations: Object.freeze(observations)})
}
