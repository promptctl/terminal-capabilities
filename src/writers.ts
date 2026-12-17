import {catalogue} from './catalogue.js'
import {colourDecision} from './presentation.js'
import {linkDecision} from './links.js'
import {prepareWriter, reason, sameScope, type Scope, type Environment, type Target} from './evidence.js'
import {machineReason, textDecision} from './decision.js'

// [LAW:domain-language] A sink names the final recipient after redirection, independently of descriptor number.
export type Writer = Target & Readonly<{sink?: string}>

// [LAW:types-are-the-program] A selected text action cannot ask its caller to reroute.
type Text = ReturnType<typeof textDecision>
function writable(text: Text): text is Text & {advice: Extract<Text['advice'], {action: {kind: 'write'}}>} {
  return text.advice.action.kind === 'write'
}

function rank(writers: readonly Writer[]) {
  if (!Array.isArray(writers)) throw new TypeError('Expected an array of writers')
  const environments = new Map<Target['env'], Environment>()
  const protectedSinks = new Set<string | undefined>()
  const scopes: Scope[] = []
  // [LAW:one-source-of-truth] The result indexes the caller's array, regardless of custom iteration order.
  const candidates = Array.from({length: writers.length}, (_, index) => {
    const writer = writers[index]!
    const {sink} = writer
    if (sink !== undefined && (typeof sink !== 'string' || !sink.length)) throw new TypeError('Invalid sink identity')
    const {input, complete} = prepareWriter(writer, environments)
    // [LAW:parse-dont-validate] A single scoped writer cannot present two independent sets of facts.
    const {scope} = input
    if (scope) {
      if (scopes.some(other => sameScope(scope, other))) throw new TypeError('Duplicate writer scope')
      scopes.push(scope)
    }
    // [LAW:one-source-of-truth] Reconcile later report aliases before ranking.
    const machine = machineReason(input)
    if (machine) protectedSinks.add(sink)
    return {sink, input, machine, complete}
  })
  const decisions = candidates.map(({sink, input, machine}) => {
    if (machine) return textDecision(input)
    const shared = sink !== undefined && protectedSinks.has(sink)
    const uncertain = protectedSinks.size && input.overlap === 'unknown' &&
      (sink === undefined || protectedSinks.has(undefined))
    const isolation = shared ? reason('sink.shared-machine') : uncertain ? reason('sink.unknown-overlap') : undefined
    return textDecision(input, isolation)
  })
  const checks = Object.freeze(decisions.map(result => result.advice))
  // [LAW:effects-at-boundaries] Only the caller holds descriptors and private sink identities.
  for (const [index, text] of decisions.entries()) {
    if (writable(text)) {
      const action = Object.freeze({kind: 'write', index} as const)
      return {checks, action, winner: {complete: candidates[index]!.complete, text}}
    }
  }
  return {checks, action: Object.freeze({kind: 'decline'} as const)}
}

export function selectWriter(writers: readonly Writer[]) {
  const {action, checks} = rank(writers)
  return Object.freeze({action, checks})
}

// [LAW:composability] Use the winning text decision and the same captured writer for both decorations.
export function planDiagnostic(writers: readonly Writer[], rules?: ReturnType<typeof catalogue>) {
  const {action, checks, winner} = rank(writers)
  if (!winner) return Object.freeze({action, checks})
  const input = winner.complete()
  const {text} = winner
  return Object.freeze({checks, action: Object.freeze({...action, text: text.advice,
    vtOutput: input.vtOutput, colour: colourDecision(input, text).advice,
    hyperlink: linkDecision(input, rules ?? catalogue(), text).advice})})
}
