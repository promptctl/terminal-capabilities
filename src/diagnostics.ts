import {references} from './catalogue.js'
import {publicPath} from './routes.js'
import {copyObservation, sameScope, type assess, type Capture, type Observation, type Operation, type Reason, type Scope} from './evidence.js'
import type {linkDecision} from './links.js'

export type Replacement = Extract<Observation, {when: 'before'}>
type Change = Readonly<{index: number; previous: Observation; replacement: Replacement}>
export type Correction = Change & Readonly<{affected: readonly Operation[]}>

// [LAW:single-enforcer] Corrections can amend a current claim, never its identity or a witnessed event.
export function amend(input: Capture, index: number, replacement: Replacement) {
  const previous = input.observations[index]
  if (!Number.isSafeInteger(index) || !previous || !input.scope || !sameScope(previous.scope, input.scope)) {
    throw new TypeError('Correction requires a current observation on this recipient')
  }
  const next = copyObservation(replacement)
  if (previous.when !== 'before' || next.when !== 'before' || !sameScope(next.scope, previous.scope) ||
      next.kind !== previous.kind || next.operation !== previous.operation || next.sample !== previous.sample) {
    throw new TypeError('Correction must preserve the scoped before-action claim')
  }
  if (previous.kind === 'permission' && previous.value === 'deny') {
    throw new TypeError('A correction cannot grant denied permission')
  }
  const observations = [...input.observations]
  observations[index] = next
  return {
    capture: Object.freeze({...input, observations: Object.freeze(observations)}),
    change: Object.freeze({index, previous, replacement: next})
  }
}

// [LAW:effects-at-boundaries] Local aliases preserve equality across observations without exposing resource names.
function aliases() {
  const names = new Map<string, number>()
  function alias(name: string) {
    if (['stdout', 'stderr', 'widget', 'browser', 'clipboard', 'display'].includes(name)) return name
    if (!names.has(name)) names.set(name, names.size + 1)
    return 'local-' + names.get(name)
  }
  return (scope: Scope) => Object.freeze({
    target: alias(scope.target), recipient: alias(scope.recipient), generation: scope.generation
  })
}

// [LAW:effects-at-boundaries] Describe only closed tokens. Never interpolate arbitrary environment text.
function token(value: string | undefined) {
  if (value === undefined) return 'absent'
  if (value === '') return 'empty'
  if (['0', '1', '2', '3', 'true', 'false'].includes(value)) return value
  return 'other'
}

type Facts = ReturnType<typeof assess>
type Decision = {facts: Facts; related?: readonly {facts: Facts; reasons: readonly Reason<string>[]; usable: boolean; support?: Facts["support"]}[]}

// [LAW:single-enforcer] Share exactly the observations consulted by the decision with its correction path.
function assessments({facts, related = []}: Decision) {
  return [facts, ...related.map(item => item.facts)]
}

export function applicable(decision: Decision) {
  return new Set(assessments(decision).flatMap(item => item.before))
}

// [LAW:no-ambient-temporal-coupling] An edit may first affect an alternative several decisions later.
// Preserve that connection when leaving each snapshot, even if nobody opened the explanation.
export function retain(decisions: Decision[], history: readonly Correction[], change: Change) {
  const uses = decisions.map(item => ({operation: item.facts.operation, before: applicable(item)}))
  return [...history, {...change, affected: []}].map(edit => {
    const affected = new Set<Operation>(edit.affected)
    for (const {operation, before} of uses) if (before.has(edit.index)) affected.add(operation)
    return {...edit, affected: [...affected]}
  })
}

function consulted(decision: Decision) {
  return {before: applicable(decision), after: new Set(assessments(decision).flatMap(item => item.after))}
}

function disposition(scope: Scope | undefined, item: Observation, index: number, used: ReturnType<typeof consulted>) {
  if (used.before.has(index)) return 'applicable'
  if (used.after.has(index)) return 'post-action'
  if (scope?.target !== item.scope.target) return 'other-target'
  if (scope.generation !== item.scope.generation) return 'other-generation'
  if (scope.recipient !== item.scope.recipient) return 'other-recipient'
  return 'other-operation'
}

type Parser = ReturnType<typeof linkDecision>['parser']

function describeParser(parser: Parser, input: Capture, facts: ReturnType<typeof assess>) {
  if (!parser) return undefined
  const {version, inferred, matches} = parser
  return Object.freeze({
    product: version.product, version: version.exact ?? 'unknown',
    source: parser.source, ...(parser.at !== undefined && {at: parser.at}),
    variant: input.build?.variant ?? (parser.source === 'environment-hint' ? 'environment-hint' : 'upstream'), inferred,
    rules: references(matches), withdrawn: parser.withdrawn,
    disposition: inferred === 'unknown' ? parser.withdrawn.length ? 'withdrawn' : 'no-match' : facts.support === 'unknown' ? 'applied'
      : facts.support === inferred ? 'corroborated' : 'superseded'
  })
}

export function details(input: Capture, decision: Decision, parser: Parser, history: readonly Correction[]) {
  const {facts, related = []} = decision
  const used = consulted(decision)
  const name = aliases()
  const scope = input.scope && name(input.scope)
  const op = facts.operation
  const observation = (item: Observation, index: number, status: ReturnType<typeof disposition>) => Object.freeze({
    index, scope: name(item.scope), operation: item.operation, source: item.source,
    kind: item.kind, when: item.when, value: item.value, disposition: status,
    ...(item.kind === 'depth' && {basis: item.basis})
  })
  const evidence = Object.freeze(input.observations.map((item, i) =>
    observation(item, i, disposition(input.scope, item, i, used))))
  // [LAW:no-ambient-temporal-coupling] A later edit can bypass a previously consulted alternative.
  const corrections = history.filter(c => used.before.has(c.index) || c.affected.includes(op)).map(c => Object.freeze({
    previous: observation(c.previous, c.index, 'applicable'), replacement: observation(c.replacement, c.index, 'applicable')
  }))
  const {env} = input
  const conventions = op === 'colour' ? Object.freeze({
    NO_COLOR: token(env.NO_COLOR), FORCE_COLOR: token(env.FORCE_COLOR),
    CLICOLOR_FORCE: token(env.CLICOLOR_FORCE), CLICOLOR: token(env.CLICOLOR)
  }) : undefined
  return Object.freeze({
    // [LAW:effects-at-boundaries] Exclude device names and private widget providers from shared reports.
    scope, output: Object.freeze({kind: input.output.kind, isTTY: input.output.isTTY}),
    registration: input.receiver && (Object.hasOwn(input.receiver.handlers ?? {}, op) ? 'registered' : 'unreported'),
    vtOutput: input.vtOutput, role: input.role, overlap: input.overlap,
    path: publicPath(input.path), formatter: input.formatter[op] ?? 'preserve',
    evidence, before: Object.freeze(evidence.filter(e => e.disposition === 'applicable').map(e => e.index)),
    after: Object.freeze(evidence.filter(e => e.disposition === 'post-action').map(e => e.index)),
    discarded: Object.freeze(evidence.filter(e => e.disposition.startsWith('other-')).map(e => e.index)),
    // [LAW:effects-at-boundaries] A full assessment carries a private scope. Report only safe fields.
    related: Object.freeze(related.map(({facts, reasons, usable, support}) => Object.freeze({
      operation: facts.operation, support: support ?? facts.support, before: facts.before, after: facts.after, reasons, usable
    }))),
    observedSupport: facts.support, parser: describeParser(parser, input, facts),
    terminfo: input.terminfo?.summary(input.env.TERM),
    conventions, corrections: Object.freeze(corrections)
  })
}
