import {captureWriter, reason, sameScope, type Scope, type Target} from './evidence.js'
import {machineReason, textDecision} from './decision.js'

// [LAW:domain-language] A sink names the final recipient after redirection, independently of descriptor number.
export type Writer = Target & Readonly<{sink?: string}>

export function selectWriter(writers: readonly Writer[]) {
  if (!Array.isArray(writers)) throw new TypeError('Expected an array of writers')
  const protectedSinks = new Set<string | undefined>()
  const scopes: Scope[] = []
  // [LAW:one-source-of-truth] The result indexes the caller's array, regardless of custom iteration order.
  const candidates = Array.from({length: writers.length}, (_, index) => {
    const writer = writers[index]!
    const {sink} = writer
    if (sink !== undefined && (typeof sink !== 'string' || !sink.length)) throw new TypeError('Invalid sink identity')
    const input = captureWriter(writer)
    // [LAW:parse-dont-validate] A single scoped writer cannot present two independent sets of facts.
    const {scope} = input
    if (scope) {
      if (scopes.some(other => sameScope(scope, other))) throw new TypeError('Duplicate writer scope')
      scopes.push(scope)
    }
    // [LAW:one-source-of-truth] Reconcile later report aliases before ranking.
    const machine = machineReason(input)
    if (machine) protectedSinks.add(sink)
    return {sink, input, machine}
  })
  const checks = Object.freeze(candidates.map(({sink, input, machine}) => {
    if (machine) return textDecision(input).advice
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
