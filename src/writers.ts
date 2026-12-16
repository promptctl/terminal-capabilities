import {captureTarget, reason, sameScope, type Scope, type Target} from './evidence.js'
import {textDecision} from './decision.js'

// [LAW:domain-language] A sink names the final recipient after redirection, independently of descriptor number.
export type Writer = Target & Readonly<{sink?: string}>

export function selectWriter(writers: readonly Writer[]) {
  const scopes: Scope[] = []
  // [LAW:one-source-of-truth] The result indexes the caller's array, regardless of custom iteration order.
  const candidates = Array.from({length: writers.length}, (_, index) => {
    const writer = writers[index]!
    const {sink} = writer
    if (sink !== undefined && (typeof sink !== 'string' || !sink.length)) throw new TypeError('Invalid sink identity')
    const input = captureTarget(writer, undefined)
    // [LAW:parse-dont-validate] A single scoped writer cannot present two independent sets of facts.
    const {scope} = input
    if (scope) {
      if (scopes.some(other => sameScope(scope, other))) throw new TypeError('Duplicate writer scope')
      scopes.push(scope)
    }
    return {sink, input}
  })
  // [LAW:one-source-of-truth] E15. Reconcile aliases before ranking, even if the report comes last.
  const protectedWriter = ({input}: typeof candidates[number]) =>
    input.role === 'machine' || input.overlap === 'machine'
  const protectedSinks = new Set(candidates.filter(protectedWriter).map(candidate => candidate.sink))
  const checks = Object.freeze(candidates.map(candidate => {
    const {sink, input} = candidate
    if (protectedWriter(candidate)) return textDecision(input).advice
    const shared = sink !== undefined && protectedSinks.has(sink)
    const uncertain = protectedSinks.size && input.overlap === 'unknown' &&
      (sink === undefined || protectedSinks.has(undefined))
    const isolation = shared ? reason('sink.shared-machine') : uncertain ? reason('sink.unknown-overlap') : undefined
    return textDecision(input, isolation).advice
  }))
  // [LAW:effects-at-boundaries] Only the caller holds descriptors and private sink identities.
  const index = checks.findIndex(check => check.action.kind === 'write')
  const action = index < 0 ? Object.freeze({kind: 'decline'} as const) : Object.freeze({kind: 'write', index} as const)
  return Object.freeze({action, checks})
}
