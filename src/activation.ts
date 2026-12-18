import {sameScope, type Scope} from './scope.js'
import type {Snapshot} from './snapshot.js'

// [LAW:domain-language] Positions are inclusive, one-based terminal cells. Label length cannot give cell width.
type Region = Readonly<{row: number; start: number; end: number}>
type Handler = Readonly<{provider: string; registration: number; uri: string}>
export type DisplayedLink = Region & Handler & Readonly<{scope: Scope; frame: number; label: string; encoding: 'osc8' | 'plain'}>
export type LinkGesture = Readonly<{
  row: number
  column: number
  callbacks: readonly (Handler & {readonly accepted: boolean; readonly region?: Region})[]
}>
export type ActivationEvidence = Readonly<{
  current: DisplayedLink | null
  observed?: Readonly<{subject: DisplayedLink; gestures: readonly LinkGesture[]}>
}>

function sameRegion(a: Region, b: Region) {
  return a.row === b.row && a.start === b.start && a.end === b.end
}
function sameHandler(a: Handler, b: Handler) {
  return a.provider === b.provider && a.registration === b.registration && a.uri === b.uri
}

function result<const K extends 'unknown' | 'unsafe', const R extends string>(status: K, reason: R) {
  return Object.freeze({status, reason})
}

// [LAW:no-ambient-temporal-coupling] A receipt for yesterday's label is missing evidence for today's.
// An old handler actually invoked on today's label is evidence against using it.
export function assessActivation(view: Snapshot, {current, observed}: ActivationEvidence) {
  if (current === null) return result('unsafe', 'registration.retired')
  const {scope, receiver} = view.input
  const {row, start, end, registration, frame} = current
  const handler = receiver?.handlers?.hyperlink
  if (!scope || !sameScope(scope, current.scope) || receiver && receiver.handle !== current.scope.recipient ||
      handler !== undefined && handler !== current.provider) {
    return result('unknown', 'recipient.changed')
  }
  // [LAW:parse-dont-validate] Compare an actual cell interval, never an inferred string width.
  if (![row, start, end, registration, frame].every(Number.isSafeInteger) ||
      row < 1 || start < 1 || start > end || end >= Number.MAX_SAFE_INTEGER || registration < 0 || frame < 0 ||
      current.encoding !== 'plain' && current.encoding !== 'osc8' ||
      ![current.label, current.provider, current.uri].every(v => typeof v === 'string' && v.length)) throw new TypeError('Invalid displayed link')
  if (!observed) return result('unknown', 'dispatch.missing')
  const {subject, gestures} = observed
  if (!sameScope(scope, subject.scope) || !sameHandler(current, subject) || !sameRegion(current, subject) ||
      frame !== subject.frame || current.encoding !== subject.encoding || current.label !== subject.label) return result('unknown', 'span.changed')

  // [LAW:single-enforcer] A single wrong dispatch outweighs any number of correct or absent observations.
  const covered = new Set<number>()
  // [LAW:verifiable-goals] Both outside cells must exist on this row to bound the action.
  const grid = receiver?.widget
  let incomplete = start === 1 || !!grid && (row > grid.rows || end >= grid.columns)
  for (const {row: sampledRow, column, callbacks} of gestures) {
    if (sampledRow !== row) {
      incomplete = true
      continue
    }
    if (!Number.isSafeInteger(column) || column < start - 1 || column > end + 1 || column < 1) {
      throw new TypeError('Gesture outside comparison')
    }
    const neighbour = column < start || column > end
    if (callbacks.length > 1 || neighbour && callbacks.length) return result('unsafe', 'dispatch.extra')
    const hit = callbacks[0]
    if (hit && (!sameHandler(current, hit) || hit.region && !sameRegion(current, hit.region))) {
      return result('unsafe', 'dispatch.mismatch')
    }
    if (covered.has(column) || !neighbour && hit?.accepted !== true) incomplete = true
    covered.add(column)
  }
  return incomplete || covered.size !== end - start + 3
    ? result('unknown', 'dispatch.incomplete') : Object.freeze({status: 'exact', reason: 'dispatch.confirmed', encoding: current.encoding} as const)
}
