import {catalogue} from './catalogue.js'
import {colourDecision} from './presentation.js'
import {linkDecision} from './links.js'
import {prepareWriter, reason, sameScope, type Scope, type WriterFacts, writerBatch, type Target} from './evidence.js'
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
  const batch = writerBatch()
  return rankCaptured(Array.from({length: writers.length}, (_, index) => {
    const writer = writers[index]!
    return {sink: writer.sink, ...prepareWriter(writer, batch)}
  }))
}

// [LAW:single-enforcer] Session views and first-use writers share the same final-sink isolation check.
export function rankCaptured<T extends {sink: string | undefined; input: WriterFacts; inactive?: boolean}>(entries: readonly T[]) {
  const protectedSinks = new Set<string | undefined>()
  const scopes: Scope[] = []
  // [LAW:one-source-of-truth] The result indexes the caller's array, regardless of custom iteration order.
  const candidates = entries.map(entry => {
    const {sink, input} = entry
    if (sink !== undefined && (typeof sink !== 'string' || !sink.length)) throw new TypeError('Invalid sink identity')
    // [LAW:parse-dont-validate] A single scoped writer cannot present two independent sets of facts.
    const {scope} = input
    if (scope) {
      if (scopes.some(other => sameScope(scope, other))) throw new TypeError('Duplicate writer scope')
      scopes.push(scope)
    }
    // [LAW:one-source-of-truth] Reconcile later report aliases before ranking.
    const machine = machineReason(input)
    if (machine) protectedSinks.add(sink)
    return {sink, input, machine, entry}
  })
  const decisions = candidates.map(({sink, input, machine, entry}) => {
    if (entry.inactive) return textDecision(input, reason('session.inactive'))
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
      return {checks, action, winner: {entry: candidates[index]!.entry, text, index}}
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
  const input = winner.entry.complete()
  const {text} = winner
  return Object.freeze({checks, action: Object.freeze({...action, text: text.advice,
    vtOutput: input.vtOutput, colour: colourDecision(input, text, rules).advice,
    hyperlink: linkDecision(input, rules ?? catalogue(), text).advice})})
}
