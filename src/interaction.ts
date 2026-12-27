import {effect} from './decision.js'
import type {Capture} from './evidence.js'
import {screen, type ScreenOperation} from './operations.js'
import type {SessionSnapshot} from './session.js'

const reversals = {
  'cursor.hide': 'cursor.show', 'cursor.save': 'cursor.restore', 'wrap.disable': 'wrap.enable',
  'margins.set': 'margins.reset', 'screen.alternate': 'screen.main'
} as const

export function initialState(input: Capture, before: readonly number[]) {
  const states = before.map(i => input.observations[i]!).filter(x => x.kind === 'state')
  return !states.length ? 'unknown' : states.every(x => x.value === states[0]!.value)
    ? states[0]!.value : 'conflict'
}

// [LAW:domain-language] A working command pair still loses an inherited alternate screen or saved cursor.
export function planScreen(input: Capture, operation: ScreenOperation) {
  if (!screen.includes(operation)) throw new TypeError('Invalid screen operation')
  const paired = Object.hasOwn(reversals, operation) ? reversals[operation as keyof typeof reversals] : undefined
  // [LAW:domain-language] For a reversible operation, disabled describes the initial state to restore.
  const request = effect(input, operation, {initialState: !!paired})
  const restore = paired && effect(input, paired)
  const initial = initialState(input, request.before)
  function choose() {
    const fallback = (cause: string) => Object.freeze({kind: 'fallback', cause} as const)
    if (!request.usable) return fallback(request.reasons[0]!.rule)
    if (!restore) return Object.freeze({kind: 'use', operation} as const)
    if (initial !== 'disabled') return fallback('initial.' + initial)
    if (!restore.usable) return fallback('restore.unavailable')
    return Object.freeze({kind: 'pair', operation, finally: restore.operation} as const)
  }
  return Object.freeze({request, restore, initial, action: choose()})
}

const controls = {
  1004: ['focus.enable', 'focus.disable', 'focus.event'],
  2004: ['paste.enable', 'paste.disable', 'paste.event'],
  2026: ['frame.open', 'frame.close', 'frame.paint']
} as const
export type InteractionMode = keyof typeof controls

// [LAW:effects-at-boundaries] A mode report authorizes no inference about paint or incoming events.
// The host releases only a successful acquisition on this attachment, without waiting for another reply.
export function planMode(view: SessionSnapshot, mode: InteractionMode, at = 0) {
  if (!Number.isInteger(mode) || !Object.hasOwn(controls, mode)) throw new TypeError('Invalid interaction mode')
  const [enter, leave, outcome] = controls[mode]
  const enable = effect(view.input, enter), disable = effect(view.input, leave)
  const observed = effect(view.input, outcome)
  const reading = view.read({kind: 'mode', mode}, at)
  const status = reading?.reply.kind === 'mode' ? reading.reply.status : 'unknown'
  function choose() {
    const keep = (cause: string) => Object.freeze({kind: 'preserve', cause} as const)
    if (view.status !== 'attached') return keep(view.status)
    if (status !== 'reset') return keep('mode.' + status)
    if (enable.blocked || disable.blocked) return keep('mode.path-unavailable')
    if (observed.blocked) return keep('effect.unavailable')
    return Object.freeze({kind: 'pair', operation: enter, finally: leave} as const)
  }
  return Object.freeze({scope: view.input.scope, generation: view.generation, mode, reading, status,
    enable, disable, observed, action: choose()})
}
