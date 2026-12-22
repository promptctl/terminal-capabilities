import {effect} from './decision.js'
import type {Capture, Operation} from './evidence.js'
import {initialState} from './interaction.js'

export type ScreenState = Readonly<{
  buffer?: 'main' | 'alternate'
  cursor?: 'visible' | 'hidden'
  saved?: 'free' | 'occupied'
}>

// [LAW:domain-language] An advertised encoder, support on this path and ownership of a change are separate facts.
export function declaration(input: Capture, name: string) {
  const entry = input.terminfo
  if (!entry || (input.env.TERM !== undefined && input.env.TERM !== entry.term)) {
    return Object.freeze({name, status: entry ? 'mismatch' : 'unqueried', corrected: false} as const)
  }
  const {corrected, result} = entry.lookup(name, 'string')
  const status = result.status !== 'value' ? result.status : result.value ? 'template' : 'empty'
  return Object.freeze({name, status, corrected} as const)
}

export function control(input: Capture, operation: Operation, names: readonly string[], reversible = false) {
  const evidence = effect(input, operation, {initialState: reversible})
  const entries = Object.freeze(names.map(name => declaration(input, name)))
  const selected = entries.find(entry => entry.status === 'template')?.name
  const reason = evidence.blocked ? evidence.reasons[0].rule
    : evidence.usable ? 'support.present' : selected ? 'terminfo.template' : 'terminfo.' + entries[0]!.status
  return Object.freeze({operation, entries, selected, evidence, reason,
    usable: !evidence.blocked && (evidence.usable || selected !== undefined)})
}

export type ScreenControl = ReturnType<typeof control>
export function reversible(input: Capture, start: Operation, enter: string, end: Operation, exit: string,
  inherited: boolean | undefined) {
  const request = control(input, start, [enter], true)
  const restore = control(input, end, [exit])
  const observed = initialState(input, request.evidence.before)
  const supplied = inherited === undefined ? 'unknown' : inherited ? 'enabled' : 'disabled'
  const initial = supplied === 'unknown' ? observed : observed === 'unknown' || supplied === observed ? supplied : 'conflict'
  const reason = !request.usable ? request.reason : initial !== 'disabled' ? 'initial.' + initial
    : !restore.usable ? 'restore.unavailable' : 'pair.available'
  return Object.freeze({request, restore, initial, reason, usable: reason === 'pair.available'})
}

export function detectScreen(input: Capture, state: ScreenState = {}) {
  const {buffer, cursor, saved} = state
  const move = (name: string) => control(input, 'cursor.relative', [name, name + '1'])
  const absolute = control(input, 'cursor.absolute', ['cup'])
  const relative = Object.freeze({up: move('cuu'), down: move('cud'), left: move('cub'), right: move('cuf')})
  const line = control(input, 'erase.line', ['el'])
  const display = control(input, 'erase.display', ['ed'])
  const save = reversible(input, 'cursor.save', 'sc', 'cursor.restore', 'rc',
    saved === 'free' ? false : saved === 'occupied' ? true : undefined)
  const hide = reversible(input, 'cursor.hide', 'civis', 'cursor.show', 'cnorm',
    cursor === 'visible' ? false : cursor === 'hidden' ? true : undefined)
  const transition = reversible(input, 'screen.alternate', 'smcup', 'screen.main', 'rmcup',
    buffer === 'main' ? false : buffer === 'alternate' ? true : undefined)
  // [LAW:no-ambient-temporal-coupling] 1049 overwrites a parent's saved position even without a separate save.
  const alternate = transition.usable && save.initial !== 'disabled'
    ? Object.freeze({...transition, usable: false, reason: 'save.' + save.initial}) : transition
  // [LAW:effects-at-boundaries] The dispatcher alone can bind input and commit a request.
  const query = control(input, 'cursor.query', ['u7'])
  const position = Object.freeze({query, reply: declaration(input, 'u6'), requires: 'dispatcher' as const})
  return Object.freeze({absolute, relative, line, display, position, save, hide, alternate})
}

export type ScreenCapabilities = ReturnType<typeof detectScreen>
