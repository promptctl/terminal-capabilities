import {effect} from './decision.js'
import type {Operation, Observation} from './evidence.js'
import type {Advice} from './snapshot.js'
import type {SessionSnapshot} from './session.js'

export const trackers = [1000, 1002, 1003] as const
export function mouseModes() { return [...trackers,1006,1016] as const }

// A pane may reset its own tracker without releasing tracking at a later hop.
export function inheritedTracking(view: SessionSnapshot) {
  const {path} = view.input
  const end = typeof path === 'object' && 'hops' in path ? path.hops.length : 0
  for (let at=0; at<=end; at++) {
    for (const mode of mouseModes()) {
      const current = view.read({kind:'mode',mode},at)?.reply
      if (current?.kind === 'mode' && (current.status === 'set' || current.status === 'permanent-set')) return true
    }
  }
  return false
}

export type MouseMode = typeof trackers[number]
export type MouseEncoding = 'legacy' | 'sgr'
export type MouseCoordinates = 'cell' | 'pixel'
export type MouseRequest = Readonly<{mode: MouseMode; encoding: MouseEncoding; coordinates: MouseCoordinates}>
export type MouseOperation = Extract<Operation, `mouse.${string}`>

type Keyboard = Advice['input.raw']
export function mouseKeyboard(view: SessionSnapshot) {
  const capability: Keyboard = view.check('input.raw')
  const {action} = capability
  if (action.kind === 'use') return Object.freeze({kind: 'available', capability, binding: action.binding} as const)
  if (action.text === 'cooked') return Object.freeze({kind: 'line', capability, binding: action.binding} as const)
  const unknown = action.cause === 'input.grant-required' || action.cause === 'input.unknown'
  return Object.freeze({kind: unknown ? 'unknown' : 'blocked', capability} as const)
}

// [LAW:domain-language] E62d. Enabling 1016 can replace 1006. A reset on the requested tracker
// alone says nothing about the parent application's tracking or encoding.
export function mouseChanges({mode,encoding,coordinates}: MouseRequest) {
  const modes: (MouseMode | 1006 | 1016)[] = [mode]
  if (coordinates === 'pixel') modes.push(1016)
  else if (encoding === 'sgr') modes.push(1006)
  return modes
}

export function planMouse(view: SessionSnapshot, request: MouseRequest) {
  return planTracking(view, request)
}

// [LAW:single-enforcer] Measured delivery supplements the caller's facts. It cannot
// bypass contradictory observations, permissions or a blocked writer.
export function planTracking(view: SessionSnapshot, {mode, encoding, coordinates}: MouseRequest,
  measured: readonly Observation[] = [], required?: readonly MouseOperation[]) {
  if (!trackers.includes(mode) || !['legacy', 'sgr'].includes(encoding) ||
      !['cell', 'pixel'].includes(coordinates) || (encoding === 'legacy' && coordinates === 'pixel')) {
    throw new TypeError('Invalid mouse request')
  }
  const readings = Object.freeze(mouseModes().map(number => {
    const reading = view.read({kind: 'mode', mode: number})
    const status = reading?.reply.kind === 'mode' ? reading.reply.status : 'unknown'
    return Object.freeze({mode: number, reading, status})
  }))
  const status = readings.find(item => item.mode === mode)!.status
  const needed: MouseOperation[] = required ? [...required] : ['mouse.press', 'mouse.release']
  if (!required && mode !== 1000) needed.push('mouse.drag')
  if (!required && mode === 1003) needed.push('mouse.move')
  needed.push(`mouse.encoding.${encoding}`, `mouse.coordinates.${coordinates}`)
  const changes = mouseChanges({mode,encoding,coordinates})
  const enable = changes.map(number => `mouse.mode.${number}.enable` as const)
  const restore = changes.reverse().map(number => `mouse.mode.${number}.restore` as const)
  needed.push(...enable, ...restore)
  const checks = new Set<MouseOperation>([...needed, 'mouse.wheel', 'mouse.modifier', 'mouse.reserved'])
  const input = measured.length ? {...view.input,
    observations: Object.freeze([...view.input.observations, ...measured])} : view.input
  const operations = Object.freeze(Object.fromEntries([...checks].map(op => [op, effect(input, op)])))
  // [LAW:one-source-of-truth] A picker uses the same binding as a direct keyboard caller.
  const keyboardFallback = mouseKeyboard(view)
  function choose() {
    const preserve = (cause: string) => Object.freeze({kind: 'preserve', cause} as const)
    if (view.status !== 'attached') return preserve(view.status)
    if (status !== 'reset') return preserve('mode.' + status)
    for (const item of readings) {
      if (item.status === 'reset') continue
      if (!changes.some(n => n === item.mode) && (item.status === 'permanent-reset' || item.status === 'unrecognised')) continue
      return preserve('mode.' + item.mode + '.' + item.status)
    }
    if (inheritedTracking(view)) return preserve('mode.inherited')
    const missing = needed.find(op => !operations[op]?.usable)
    if (missing) return preserve('operation.' + missing)
    return Object.freeze({kind: 'pair', operations: Object.freeze(enable), finally: Object.freeze(restore)} as const)
  }
  return Object.freeze({scope: view.input.scope, generation: view.generation, status, readings,
    request: Object.freeze({mode, encoding, coordinates}), operations, keyboardFallback, action: choose()})
}
