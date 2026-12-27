// STUB D8.5 · promptctl-input-owner-fjg.pu2 · detectGestures
// F66/F82 · mouse.md. Infer tracking and units from the received wire and target callback.
// [LAW:single-enforcer] Reuse planMouse for mode pairing and its independent keyboard
// fallback. Never substitute cooked access for a raw binding.
import type {SessionSnapshot} from './session.js'
import type {Layout} from './layout.js'
import type {planMouse, MouseRequest} from './mouse.js'
import type {Reasons, Scope, Support} from './evidence.js'

type Gesture = 'press' | 'release' | 'move' | 'drag' | 'wheel'
type Point = Readonly<{column: number; row: number}>
export type PointerTrial = Readonly<{
  scope: Scope
  layout: Layout
  stimulus: Gesture
  modifiers: readonly string[]
  bytes: Uint8Array
  callback?: Readonly<{kind: Gesture; at: Point; modifiers: readonly string[]}>
  reservedBy?: 'host' | 'pane'
}>
export type DetectGestures = (
  view: SessionSnapshot, layout: Layout, trials: readonly PointerTrial[]
) => Readonly<{
  events: Readonly<Record<Gesture | 'modifiers', Support>>
  choose(gesture: Gesture, modifiers: readonly string[]): Readonly<{
    action: Readonly<
      | {kind: 'track'; request: MouseRequest; tracking: ReturnType<typeof planMouse>}
      | {kind: 'preserve' | 'keyboard' | 'skip'}
    >
    keyboard: ReturnType<typeof planMouse>['keyboardFallback']
    reasons: Reasons<string>
  }>
}>
// Cross a resize and pane conversion. Missing pixel scale cannot yield a cell.
// Check a reserved gesture, lost release, inherited tracker and the next click after exit.
