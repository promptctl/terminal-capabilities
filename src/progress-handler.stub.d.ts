// STUB D11.1 · promptctl-attention-xkx.8c3 · detectProgress
// Q12.1 · F38/F71, C6.md E67. Supply registrations in actual dispatch order.
// [LAW:one-source-of-truth] Derive planProgress's handler argument from the active
// registrations, observation of interception, measured build and route. Check clear too.
import type {Scope, Reasons} from './evidence.js'
import type {SessionSnapshot} from './session.js'
import type {planProgress, AttentionRequest} from './surfaces.js'

export type Handler = Readonly<{
  protocol: AttentionRequest['protocol']
  registration: number
  accepts: 'all' | 'progress' | 'clear' | 'notice'
  dispatch: 'consume' | 'continue' | 'unknown'
  surface: 'bar' | 'notification' | 'bell' | 'unknown'
}>
export type Handlers = Readonly<{scope: Scope; ordered: readonly Handler[]; complete: boolean}>
export type DetectProgress = (view: SessionSnapshot, handlers: Handlers) => Readonly<{
  update: 'bar' | 'alert' | 'both' | 'neither' | 'unknown'
  clear: 'bar' | 'alert' | 'both' | 'neither' | 'unknown'
  plan: ReturnType<typeof planProgress>
  reasons: Reasons<string>
}>
// Replay OSC 9;4 through both registration orders. Confirm a positive alert control,
// zero unintended alerts, and disappearance of the actual bar on cancel.
