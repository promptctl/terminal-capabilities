import {copyScope, sameScope, keyEventStrategy, type KeyEventScope, type KeyEventEncoding,
  type KeyEventPhase, type KeyEventSource, type KeyEventSelection} from './key-events.js'
import {interpretKeyboard, type KeyboardFence, type KeyboardInterpretation} from './keyboard.js'
import type {ProbeResult} from './coordinator.js'
import {reason, type Reasons} from './evidence.js'

// [LAW:no-ambient-temporal-coupling] E61d changes protocols without changing PTYs.
export type KeyboardScope = KeyEventScope & Readonly<{protocolGeneration: string}>
export type KeyBinding = Readonly<{key: string; modifiers: readonly string[]; phase: KeyEventPhase}>
export type KeyTrial = Readonly<{
  scope: KeyboardScope
  source: KeyEventSource
  stimulus: Pick<KeyBinding, 'key' | 'modifiers'>
  held?: boolean
  bytes: Uint8Array
  callbacks: readonly KeyBinding[]
}>
export type KeyboardDetection = Readonly<{
  report?: KeyboardInterpretation
  choose(binding: KeyBinding): Readonly<{
    selection: KeyEventSelection
    candidates: readonly KeyEventEncoding[]
    reasons: Reasons<string>
    action: 'bind' | 'ambiguous' | 'skip'
  }>
}>

const modifiers = ['shift','alt','ctrl','super','hyper','meta','capsLock','numLock']
const phases: readonly KeyEventPhase[] = ['press','repeat','release']
const names: Readonly<Record<string, number>> = {Tab: 9, Enter: 13, Escape: 27, Backspace: 127}

function identity({key, modifiers: active}: KeyTrial['stimulus']) {
  let mask = 0
  for (const name of active) {
    const index = modifiers.indexOf(name)
    if (index < 0) throw new TypeError('Unknown key modifier')
    mask |= 1 << index
  }
  // [LAW:domain-language] Grouped text callbacks such as "aa" do not identify one key.
  const code = Object.hasOwn(names, key) ? names[key]! : [...key].length === 1 ? key.codePointAt(0)! : -1
  return {code, mask, id: code + '/' + mask}
}

type Event = {encoding: KeyEventEncoding; code: number; mask: number; phase: KeyEventPhase}

// [LAW:effects-at-boundaries] Recognise a complete, isolated gesture capture. Never scan
// arbitrary user input for embedded keys. An opaque frame invalidates this comparison.
function decode(bytes: Uint8Array): Event[] {
  let text = ''
  for (const byte of bytes) {
    if (byte > 127) return []
    text += String.fromCharCode(byte)
  }
  const events: Event[] = []
  const extended = /\x1b\[(?:(\d+)(?:;(\d+)(?::([123]))?)?u|27;(\d+);(\d+)~)/y
  for (let i = 0; i < text.length;) {
    const byte = text.charCodeAt(i++)
    if (byte === 27 && i < text.length) {
      extended.lastIndex = i - 1
      const match = extended.exec(text)
      if (!match) return []
      const [,key,mods,phase,otherMods,otherKey] = match
      events.push({encoding: otherKey ? 'modifyOtherKeys' : phase ? 'kitty-events' : 'csi-u',
        code: Number(key ?? otherKey), mask: Number(mods ?? otherMods ?? 1) - 1,
        phase: phases[Number(phase ?? 1) - 1]!})
      i = extended.lastIndex
    } else {
      const ctrl = byte >= 1 && byte <= 26 && ![8,9,10,13].includes(byte)
      events.push({encoding: 'legacy', code: ctrl ? byte + 96 : byte, mask: ctrl ? 4 : 0, phase: 'press'})
    }
  }
  return events
}

function alias(event: Event, {code, mask}: ReturnType<typeof identity>) {
  if (event.encoding !== 'legacy' || ![0,8,9,10,13,27,28,29,30,31,127].includes(event.code)) return false
  return (event.code === code && mask === 0) ||
    (mask === 4 && (code & 31) === event.code && code >= 32 && code < 128)
}

export function detectKeyboard(scope: KeyboardScope, trials: readonly KeyTrial[],
  negotiation?: Readonly<{scope: KeyboardScope; result: ProbeResult; fence?: KeyboardFence}>): KeyboardDetection {
  const target = copyScope(scope), generation = scope.protocolGeneration
  if (typeof generation !== 'string' || !generation) throw new TypeError('Expected keyboard protocol generation')
  const current = (s: KeyboardScope) => sameScope(target, s) && s.protocolGeneration === generation
  const report = negotiation && current(negotiation.scope)
    ? interpretKeyboard(negotiation.result, negotiation.fence) : undefined
  const samples = trials.flatMap((trial, index) => {
    if (!current(trial.scope) || trial.source === 'injected') return []
    const key = identity(trial.stimulus)
    const callbacks = trial.callbacks.map(c => ({id: identity(c).id, phase: c.phase}))
    const events = decode(trial.bytes)
    const ambiguous = events.some(e => alias(e, key))
    const held = trial.held || events.some(e => e.phase === 'repeat') || callbacks.some(c => c.phase === 'repeat')
    return [{index, key, source: trial.source, callbacks, events, ambiguous, held}]
  })

  function choose(binding: KeyBinding) {
    const key = identity(binding), phase = binding.phase
    if (key.code < 0 || !phases.includes(phase)) throw new TypeError('Expected one key and event phase')
    const delivered = (s: typeof samples[number]) => s.callbacks.some(c => c.id === key.id && c.phase === phase)
    const relevant = samples.filter(sample => sample.key.id === key.id && (phase !== 'repeat' || sample.held))
    const rows = relevant.map(sample => {
      const matches = sample.events.filter(e => e.code === key.code && e.mask === key.mask && e.phase === phase)
      const encodings = [...new Set(matches.map(e => e.encoding))]
      return {...sample, encodings, dispatched: delivered(sample)}
    })
    const candidates = Object.freeze([...new Set(rows.flatMap(row => row.encodings))])
    const collisions = samples.filter(sample => sample.key.id !== key.id && (delivered(sample) ||
      sample.events.some(e => e.code === key.code && e.mask === key.mask && e.phase === phase)))
    const ambiguous = (candidates.length > 0 && collisions.length > 0) || (phase === 'press' && rows.some(row => row.ambiguous)) || candidates.length > 1
    // [LAW:single-enforcer] A missing phase on a second trial must challenge an earlier success.
    const observations = candidates.flatMap(encoding => rows.map(row => ({
      scope: target, source: row.source, key: key.id, phase, encoding,
      wireReceived: row.encodings.includes(encoding), dispatched: row.dispatched && !ambiguous
    })))
    const selection = keyEventStrategy({scope: target, preference: candidates, fallback: 'legacy',
      observations}).choose(key.id, phase)
    const action = ambiguous ? 'ambiguous' : selection.kind === 'observed' ? 'bind' : 'skip'
    const cause = ambiguous ? 'ambiguous' : relevant.length && !candidates.length ? 'no-matching-event' : selection.outcome
    const reasons = Object.freeze([reason('key.' + cause, [...relevant, ...collisions].map(row => row.index))] as const)
    return Object.freeze({action, candidates, selection, reasons} as const)
  }
  return Object.freeze({choose, ...(report && {report})})
}
