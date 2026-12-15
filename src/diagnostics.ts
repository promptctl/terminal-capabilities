import {copyObservation, sameScope, type assess, type Capture, type Observation, type Scope} from './evidence.js'
import type {linkDecision} from './links.js'

export type Replacement = Extract<Observation, {when: 'before'}>
export type Correction = Readonly<{index: number; previous: Observation; replacement: Replacement}>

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

function discarded(scope: Scope | undefined, item: Observation, op: string) {
  if (scope?.target !== item.scope.target) return 'other-target'
  if (scope.generation !== item.scope.generation) return 'other-generation'
  if (scope.recipient !== item.scope.recipient) return 'other-recipient'
  if (item.operation !== op && !(op === 'colour' && item.operation.startsWith('colour.'))) return 'other-operation'
  return item.when === 'after' ? 'post-action' : 'applicable'
}

type Parser = ReturnType<typeof linkDecision>['parser']

function describeParser(parser: Parser, input: Capture, facts: ReturnType<typeof assess>) {
  if (!parser) return undefined
  const {version, inferred, matches} = parser
  // [LAW:domain-language] Extension positions identify caller rules without logging their free-form IDs.
  const rules = matches.map(rule => rule.extensionIndex === undefined
    ? Object.freeze({origin: 'published', id: rule.id, citation: rule.citation} as const)
    : Object.freeze({origin: 'caller', index: rule.extensionIndex} as const))
  return Object.freeze({
    product: version.product, version: version.exact ?? 'unknown',
    variant: input.build?.variant ?? 'environment-hint', inferred, rules: Object.freeze(rules),
    disposition: inferred === 'unknown' ? 'no-match' : facts.support === 'unknown' ? 'applied'
      : facts.support === inferred ? 'corroborated' : 'superseded'
  })
}

export function details(input: Capture, facts: ReturnType<typeof assess>, parser: Parser, history: readonly Correction[]) {
  const name = aliases()
  const scope = input.scope && name(input.scope)
  const op = facts.operation
  const observation = (item: Observation, index: number) => Object.freeze({
    index, scope: name(item.scope), operation: item.operation, source: item.source,
    kind: item.kind, when: item.when, value: item.value, disposition: discarded(input.scope, item, op)
  })
  const evidence = Object.freeze(input.observations.map(observation))
  const corrections = history.filter(c => discarded(input.scope, c.previous, op) === 'applicable').map(c => Object.freeze({
    previous: observation(c.previous, c.index), replacement: observation(c.replacement, c.index)
  }))
  const {env} = input
  const conventions = op === 'colour' ? Object.freeze({
    NO_COLOR: token(env.NO_COLOR), FORCE_COLOR: token(env.FORCE_COLOR),
    CLICOLOR_FORCE: token(env.CLICOLOR_FORCE), CLICOLOR: token(env.CLICOLOR)
  }) : undefined
  return Object.freeze({
    scope, output: input.output, role: input.role, overlap: input.overlap,
    path: input.path, formatter: input.formatter[op] ?? 'preserve',
    evidence, before: Object.freeze(evidence.filter(e => e.disposition === 'applicable').map(e => e.index)),
    after: Object.freeze(evidence.filter(e => e.disposition === 'post-action').map(e => e.index)),
    discarded: Object.freeze(evidence.filter(e => e.disposition.startsWith('other-')).map(e => e.index)),
    observedSupport: facts.support, parser: describeParser(parser, input, facts),
    terminfo: input.terminfo?.summary(input.env.TERM),
    conventions, corrections: Object.freeze(corrections)
  })
}
