import {context, display} from './decision.js'
import {reason, type Capture, type Operation} from './evidence.js'
import {screen, type ScreenOperation} from './operations.js'
import type {SessionSnapshot} from './session.js'

// [LAW:single-enforcer] An interactive change and its reversal travel through the same checks.
function capability(input: Capture, operation: Operation) {
  const {facts, blocks, active, delivery} = context(input, operation)
  if (!display(input) || input.role === 'pager') blocks.push(reason('sink.noninteractive'))
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  if (active.some(x => x.kind === 'preference' && x.value === 'never')) blocks.push(reason('operation.disabled'))
  if (facts.support === 'unsupported' || facts.support === 'conflict') blocks.push(facts.reasons[0])
  return Object.freeze({...facts, delivery, blocked: blocks.length > 0,
    reasons: Object.freeze([...blocks, ...facts.reasons]), usable: !blocks.length && facts.support === 'supported'})
}

const reversals = {
  'cursor.hide': 'cursor.show', 'cursor.save': 'cursor.restore', 'wrap.disable': 'wrap.enable',
  'margins.set': 'margins.reset', 'screen.alternate': 'screen.main'
} as const

// [LAW:domain-language] A working command pair still loses an inherited alternate screen or saved cursor.
export function planScreen(input: Capture, operation: ScreenOperation) {
  if (!screen.includes(operation)) throw new TypeError('Invalid screen operation')
  const request = capability(input, operation)
  const paired = Object.hasOwn(reversals, operation) ? reversals[operation as keyof typeof reversals] : undefined
  const restore = paired && capability(input, paired)
  const states = request.before.map(i => input.observations[i]!).filter(x => x.kind === 'state')
  const initial = !states.length ? 'unknown' : states.every(x => x.value === states[0]!.value)
    ? states[0]!.value : 'conflict'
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
export function planMode(view: SessionSnapshot, mode: InteractionMode) {
  if (!Number.isInteger(mode) || !Object.hasOwn(controls, mode)) throw new TypeError('Invalid interaction mode')
  const [enter, leave, effect] = controls[mode]
  const enable = capability(view.input, enter), disable = capability(view.input, leave)
  const observed = capability(view.input, effect)
  const reading = view.read({kind: 'mode', mode})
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
