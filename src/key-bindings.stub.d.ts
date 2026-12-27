// STUB D8.1 · promptctl-input-owner-fjg.45e · detectKeyboard
// F36/F65 · keyboard.md and key-events.md. Pair one observed gesture with wire and callback.
// [LAW:one-source-of-truth] interpretKeyboard owns query meaning. Derive observations for
// keyEventStrategy only after checking scope, modifiers, protocol changes and legacy collisions.
import type {KeyEventEncoding, KeyEventPhase, KeyEventScope, KeyEventSource, KeyEventSelection} from './key-events.js'
import type {KeyboardFence, KeyboardInterpretation} from './keyboard.js'
import type {ProbeResult} from './coordinator.js'
import type {Reasons} from './evidence.js'

export type KeyBinding = Readonly<{key: string; modifiers: readonly string[]; phase: KeyEventPhase}>
export type KeyTrial = Readonly<{
  scope: KeyEventScope
  source: KeyEventSource
  stimulus: KeyBinding
  bytes: Uint8Array
  callbacks: readonly KeyBinding[]
}>
export type DetectKeyboard = (
  scope: KeyEventScope, trials: readonly KeyTrial[],
  negotiation?: Readonly<{result: ProbeResult; fence?: KeyboardFence}>
) => Readonly<{
  report?: KeyboardInterpretation
  choose(binding: KeyBinding): Readonly<{
    selection: KeyEventSelection
    candidates: readonly KeyEventEncoding[]
    reasons: Reasons<string>
    action: 'bind' | 'ambiguous' | 'skip'
  }>
}>
// Challenge zero flags vs timeout, modifyOtherKeys vs CSI-u, and a filtered kitty release.
// Never treat an injected callback or an indistinguishable legacy binding as proof of delivery.
