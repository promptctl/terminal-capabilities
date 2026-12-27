// STUB D11.2 · promptctl-attention-xkx.zyw · planBuildProgress
// W10 · F04/F71. Re-evaluate on D8.6 writer, role, CI, handler and layout changes.
// [LAW:single-enforcer] Use writer ranking before planProgress, detectScreen and planText.
// FORCE_COLOR cannot authorise motion. Never direct a spinner to a rejected sink.
import type {FrameWriter} from './frame.js'
import type {Handlers} from './progress-handler.stub.js'
import type {Reasons, Scope} from './evidence.js'

export type ProgressWriter = FrameWriter & Readonly<{handlers?: Handlers}>
export type ProgressOwner = Readonly<{scope: Scope; registration: number}>
export type PlanBuildProgress = (
  outputs: readonly ProgressWriter[], glyphs: readonly string[], previous?: ProgressOwner
) => Readonly<{
  action: Readonly<
    | {kind: 'bar'; index: number; owner: ProgressOwner}
    | {kind: 'spinner'; index: number; glyphs: readonly string[]}
    | {kind: 'report'; index: number}
    | {kind: 'skip'}
  >
  clear?: ProgressOwner
  reasons: Reasons<string>
}>
// Bound output through a pager or logger. Check JSON on stdout and a separate diagnostic
// without colour. Interrupt after a handler swap. Never clear the new owner's bar.
