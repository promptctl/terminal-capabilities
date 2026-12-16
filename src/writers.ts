import {capture, reason, type Target} from './evidence.js'
import {textDecision} from './decision.js'

// [LAW:domain-language] A sink names the final recipient after redirection, independently of descriptor number.
export type Writer = Target & Readonly<{sink?: string}>

export function selectWriter(writers: readonly Writer[]) {
  const candidates = Array.from(writers, writer => {
    const {sink} = writer
    if (sink !== undefined && (typeof sink !== 'string' || !sink.length)) throw new TypeError('Invalid sink identity')
    return {sink, input: capture(writer)}
  })
  // [LAW:one-source-of-truth] E15. Reconcile aliases before ranking, even if the report comes last.
  const protectedSinks = new Set(candidates.filter(({input}) =>
    input.role === 'machine' || input.overlap === 'machine').map(candidate => candidate.sink))
  const checks = Object.freeze(candidates.map(({sink, input}) => {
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
