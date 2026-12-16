import {effect} from './decision.js'
import type {Operation} from './evidence.js'
import type {Advice} from './snapshot.js'
import type {SessionSnapshot} from './session.js'

const trackers = [1000, 1002, 1003] as const
export type MouseMode = typeof trackers[number]
export type MouseEncoding = 'legacy' | 'sgr'
export type MouseCoordinates = 'cell' | 'pixel'
export type MouseRequest = Readonly<{mode: MouseMode; encoding: MouseEncoding; coordinates: MouseCoordinates}>
type MouseOperation = Extract<Operation, `mouse.${string}`>

type Keyboard = Advice['input.raw']
function keyboardChoice(capability: Keyboard) {
  const {action} = capability
  if (action.kind === 'use') return Object.freeze({kind: 'available', capability, binding: action.binding} as const)
  if (action.text === 'cooked') return Object.freeze({kind: 'line', capability, binding: action.binding} as const)
  const unknown = action.cause === 'input.grant-required' || action.cause === 'input.unknown'
  return Object.freeze({kind: unknown ? 'unknown' : 'blocked', capability} as const)
}

// [LAW:domain-language] E62d. Enabling 1016 can replace 1006. A reset on the requested tracker
// alone says nothing about the parent application's tracking or encoding.
export function planMouse(view: SessionSnapshot, {mode, encoding, coordinates}: MouseRequest) {
  if (!trackers.includes(mode) || !['legacy', 'sgr'].includes(encoding) ||
      !['cell', 'pixel'].includes(coordinates) || (encoding === 'legacy' && coordinates === 'pixel')) {
    throw new TypeError('Invalid mouse request')
  }
  const readings = Object.freeze([...trackers, 1006, 1016].map(number => {
    const reading = view.read({kind: 'mode', mode: number})
    const status = reading?.reply.kind === 'mode' ? reading.reply.status : 'unknown'
    return Object.freeze({mode: number, reading, status})
  }))
  const status = readings.find(item => item.mode === mode)!.status
  const needed: MouseOperation[] = ['mouse.press', 'mouse.release',
    `mouse.encoding.${encoding}`, `mouse.coordinates.${coordinates}`]
  if (mode !== 1000) needed.push('mouse.drag')
  if (mode === 1003) needed.push('mouse.move')
  const changes: (MouseMode | 1006 | 1016)[] = [mode]
  if (coordinates === 'pixel') changes.push(1016)
  else if (encoding === 'sgr') changes.push(1006)
  const enable = changes.map(number => `mouse.mode.${number}.enable` as const)
  const restore = changes.reverse().map(number => `mouse.mode.${number}.restore` as const)
  needed.push(...enable, ...restore)
  const checks: MouseOperation[] = [...needed, 'mouse.wheel', 'mouse.modifier', 'mouse.reserved']
  const operations = Object.freeze(Object.fromEntries(checks.map(op => [op, effect(view.input, op)])))
  // [LAW:one-source-of-truth] A picker uses the same binding as a direct keyboard caller.
  const keyboardFallback = keyboardChoice(view.check('input.raw'))
  function choose() {
    const preserve = (cause: string) => Object.freeze({kind: 'preserve', cause} as const)
    if (view.status !== 'attached') return preserve(view.status)
    if (status !== 'reset') return preserve('mode.' + status)
    for (const item of readings) {
      if (item.status === 'reset') continue
      if (!changes.some(n => n === item.mode) && (item.status === 'permanent-reset' || item.status === 'unrecognised')) continue
      return preserve('mode.' + item.mode + '.' + item.status)
    }
    const missing = needed.find(op => !operations[op]?.usable)
    if (missing) return preserve('operation.' + missing)
    return Object.freeze({kind: 'pair', operations: Object.freeze(enable), finally: Object.freeze(restore)} as const)
  }
  return Object.freeze({scope: view.input.scope, generation: view.generation, status, readings,
    request: Object.freeze({mode, encoding, coordinates}), operations, keyboardFallback, action: choose()})
}
