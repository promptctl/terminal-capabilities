import {planMode} from './interaction.js'
import type {SessionSnapshot} from './session.js'
import type {FramePlan} from './frame.js'
import {obstacle, type Readiness} from './coordinator.js'
import {probeRefusal} from './decision.js'
import {reason} from './evidence.js'

export type FrameReceipt = Readonly<{
  sink: string
  responder: number
  generation: number
  matches(view: SessionSnapshot): boolean
}>
export type FrameOwner = 'inherited' | 'none' | 'unknown' | FrameReceipt
export type FrameWindow = ReturnType<typeof detectFrameWindow>

// [LAW:effects-at-boundaries] The scheduler retains the receipt only on accepted open,
// and releases it only on accepted close. A delayed redraw does not cancel cleanup.
export function detectFrameWindow(view: SessionSnapshot, frame: FramePlan, readiness: Readiness,
  owner: FrameOwner = 'unknown') {
  const {path} = view.input
  const end = path === 'direct' ? 0 : typeof path === 'object' && 'hops' in path && path.end === 'display'
    ? path.hops.length : undefined
  const mode = planMode(view, 2026, end)
  const selected = frame.kind === 'write' && frame.selected(view)
  const sink = selected ? frame.sink : undefined
  const owned = typeof owner === 'object'
  const matches = end !== undefined && (end === 0 || mode.reading?.responder === end)
  const hops = typeof path === 'object' && 'hops' in path ? path.hops.length : 0
  // [LAW:domain-language] A reset at the display cannot release a pane's inherited frame.
  let set = false
  for (let at = 0; at <= hops; at++) {
    const state = view.read({kind:'mode',mode:2026},at)?.reply
    if (state?.kind === 'mode' && (state.status === 'set' || state.status === 'permanent-set')) set = true
  }
  const current = selected && frame.current()
  const inherited = owner === 'inherited' || set || readiness.frameOpen
  const delivered = (effect: typeof mode.enable) =>
    !effect.blocked && effect.delivery.outcome === 'delivered' && effect.delivery.at === end

  function transition() {
    if (owned) {
      if (!sink || owner.sink !== sink || !owner.matches(view) || owner.responder !== end) return 'lost-recipient'
      if (readiness.writable === false || !delivered(mode.disable)) return 'close-unavailable'
      return 'close-owned'
    }
    if (inherited) return 'preserve'
    if (readiness.writable === false || !current || !sink) return 'no-current-writer'
    if (owner !== 'none') return 'unknown-owner'
    if (!matches) return 'unbound-responder'
    if (mode.action.kind === 'preserve') return mode.action.cause
    if (!delivered(mode.enable) || !delivered(mode.disable)) return 'unknown-route'
    return 'pair'
  }

  const cause = transition()
  const update = cause === 'pair' || cause === 'close-owned' || cause === 'preserve'
    ? cause : owned ? 'preserve' : 'unsynchronised'
  const blocked = probeRefusal(view.input) ?? obstacle(readiness)
  const transient = blocked === 'paste' || blocked === 'open-frame' || blocked === 'buffered-input'
  const probe = !selected || (blocked && !transient) ? 'decline'
    : owned || inherited || !current || blocked ? 'defer' : 'eligible'
  const reasons = Object.freeze([reason('frame.' + cause), reason('probe.' + (blocked ?? probe))] as const)
  const acquisition: FrameReceipt | undefined = update === 'pair' && selected && sink && end !== undefined
    ? Object.freeze({sink, responder:end, generation:view.generation, matches:frame.selected}) : undefined
  return Object.freeze({mode, update, probe, reasons, acquisition,
    closePending: owned, sink: owned ? owner.sink : sink} as const)
}
