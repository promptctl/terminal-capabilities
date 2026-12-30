import {copyScope, sameScope, supportOf, type Scope} from './scope.js'
export {copyScope, sameScope, supportOf, type Scope, type Support} from './scope.js'
import {captureOutput, observeOutput, type Output} from './endpoint.js'
import {selectInput, type InputHandle} from './input.js'
import {colourEncoding, operations} from './operations.js'
import {copyPath, type Path} from './routes.js'
import {preferences, type ColourIntent, type Depth, type Resolver} from './preferences.js'
import {products, type Build} from './versions.js'
import {describeTerminfo, type Terminfo} from './terminfo.js'

export type Operation = ReturnType<typeof operations>[number]
const sources = ['writer', 'launcher', 'widget', 'provider', 'host', 'measurement'] as const
export type Source = typeof sources[number]

// [LAW:types-are-the-program] F61. Every claim about a string carries the sample it describes.
type SampleOperation = Extract<Operation, `text.${string}`>
type Subject = {operation: SampleOperation; sample: string} |
  {operation: Exclude<Operation, SampleOperation>; sample?: never}
// [LAW:one-source-of-truth] Host bit counts are distinct from FORCE_COLOR levels.
export const hostDepths = {1: 'none', 4: 'basic', 8: 'indexed', 24: 'rgb'} as const
export type Observation = Readonly<{
  scope: Scope
  source: Source
} & Subject & (
  | {when: 'before'; operation: 'colour'; kind: 'depth'; value: keyof typeof hostDepths; basis: 'unforced' | 'effective'}
  | {when: 'before'; kind: 'support'; value: boolean}
  | {when: 'before'; kind: 'permission'; value: 'allow' | 'deny'}
  | {when: 'before'; kind: 'state'; value: 'enabled' | 'disabled'}
  | {when: 'before'; kind: 'preference'; value: 'always' | 'never' | 'auto'}
  | {when: 'after'; kind: 'effect'; value: 'succeeded' | 'failed' | 'unobserved'}
)>

const routingKeys = ['TERM', 'TMUX', 'STY'] as const
const presentationKeys = [
  'TERM_PROGRAM', 'TERM_PROGRAM_VERSION', 'VTE_VERSION', 'COLORTERM',
  'NO_COLOR', 'FORCE_COLOR', 'CLICOLOR', 'CLICOLOR_FORCE', 'CI', 'LANG', 'LC_ALL', 'LC_CTYPE'
] as const
type EnvironmentKey = typeof routingKeys[number] | typeof presentationKeys[number]
export type Environment = Readonly<Partial<Record<EnvironmentKey, string>>>
type Formatter = Partial<Record<Operation, 'preserve' | 'escape' | 'strip' | 'unknown'>>
const roles = ['human', 'machine', 'pager'] as const
const overlaps = ['unknown', 'separate', 'machine'] as const
export type Target = Readonly<{
  output: Output
  env?: Readonly<Record<string, string | undefined>>
  inputs?: readonly InputHandle[]
  role?: typeof roles[number]
  overlap?: typeof overlaps[number]
  formatter?: Readonly<Formatter>
  build?: Build
  terminfo?: Terminfo
  path?: 'direct' | 'unknown' | Path | Readonly<{blockedAt: number}>
  activation?: 'exact' | 'unknown' | 'unsafe'
  links?: 'always' | 'never' | 'auto'
  colour?: ColourIntent
  resolveColour?: Resolver
  depth?: Depth | 'none' | 'unknown'
  motion?: 'always' | 'never' | 'auto'
  glyph?: 'unicode' | 'ascii' | 'auto'
} & ({scope: Scope; observations?: readonly Observation[]} | {scope?: never; observations?: never})>

function copySubject({operation, sample}: Subject): Subject {
  if (typeof operation !== 'string') throw new TypeError('Invalid operation')
  if (typeof sample === 'string' && operation.startsWith('text.')) {
    return {operation, sample}
  }
  if (sample === undefined && !operation.startsWith('text.')) return {operation}
  throw new TypeError('Only text properties require an exact sample')
}

export function copyObservation(item: Observation, vocabulary = operations()): Observation {
  const {scope, source, kind, when, value} = item
  const subject = copySubject(item)
  if (!sources.includes(source) || !vocabulary.includes(subject.operation)) throw new TypeError('Observation needs an operation and source')
  const claim = {scope: copyScope(scope), source, ...subject}
  switch (kind) {
    case 'depth': {
      const {basis} = item
      if (when === 'before' && subject.operation === 'colour' && (basis === 'unforced' || basis === 'effective') &&
          typeof value === 'number' && Object.hasOwn(hostDepths, value)) {
        return Object.freeze({scope: claim.scope, operation: subject.operation, source, kind, when, value, basis})
      }
      break
    }
    case 'support':
      if (when === 'before' && typeof value === 'boolean') return Object.freeze({...claim, kind, when, value})
      break
    case 'permission':
      if (when === 'before' && (value === 'allow' || value === 'deny')) return Object.freeze({...claim, kind, when, value})
      break
    case 'state':
      if (when === 'before' && (value === 'enabled' || value === 'disabled')) return Object.freeze({...claim, kind, when, value})
      break
    case 'preference':
      if (when === 'before' && (value === 'always' || value === 'never' || value === 'auto')) return Object.freeze({...claim, kind, when, value})
      break
    case 'effect':
      if (when === 'after' && (value === 'succeeded' || value === 'failed' || value === 'unobserved')) return Object.freeze({...claim, kind, when, value})
  }
  throw new TypeError('Invalid observation value or phase')
}

export function copyBuild(build: Build) {
  const {product, version, binary, variant = 'upstream'} = build
  if (!products.includes(product) ||
    !['upstream', 'fork', 'backport', 'unknown'].includes(variant) ||
    (version !== undefined && typeof version !== 'string') ||
    (binary !== undefined && typeof binary !== 'string')) throw new TypeError('Invalid build')
  return Object.freeze({product, variant, ...(version === undefined ? {} : {version}),
    ...(binary === undefined ? {} : {binary})})
}

// [LAW:domain-language] F32 shows why a layer hint defeats the ordinary direct-writer assumption.
function pathOf(path: Target['path'], env: Environment, vocabulary: readonly Operation[]) {
  if (path === undefined) {
    const layered = env.TMUX !== undefined || env.STY !== undefined || /^(tmux|screen)(-|$)/.test(env.TERM ?? '')
    return layered ? 'unknown' : 'direct'
  }
  if (path === 'direct' || path === 'unknown') return path
  if ('hops' in path) return copyPath(path, vocabulary)
  const {blockedAt} = path
  if (!Number.isSafeInteger(blockedAt) || blockedAt < 0) throw new TypeError('Invalid blocking hop')
  return Object.freeze({blockedAt})
}

function readEnvironment(env: Target['env'], fields: readonly EnvironmentKey[]) {
  const selected: Partial<Record<EnvironmentKey, string>> = {}
  for (const key of fields) {
    const value = env?.[key]
    if (value !== undefined) {
      if (typeof value !== 'string') throw new TypeError('Expected string for ' + key)
      selected[key] = value
    }
  }
  return selected
}

// [LAW:effects-at-boundaries] Neither enumerate a process environment nor retain a live stream.
function routing(target: Target, environment: Environment, output: ReturnType<typeof observeOutput>) {
  const {role = 'human', overlap = 'unknown', formatter = {}, scope, observations} = target
  if (!roles.includes(role) || !overlaps.includes(overlap)) throw new TypeError('Invalid role or overlap')
  if (observations !== undefined && !Array.isArray(observations)) throw new TypeError('Expected an observation list')
  if (observations && !scope) throw new TypeError('Observations require an explicit target scope')
  const transforms: Formatter = {}
  const vocabulary = operations()
  const path = pathOf(target.path, environment, vocabulary)
  const pager = role === 'pager' || typeof path === 'object' && 'hops' in path &&
    path.hops.some(h => h.kind === 'less' && h.output === 'tty')
  const descriptor = captureOutput(output, pager)
  for (const op of vocabulary) {
    const value = formatter[op]
    if (value === undefined) continue
    if (value !== 'strip' && value !== 'escape' && value !== 'preserve' && value !== 'unknown') throw new TypeError('Invalid formatter')
    transforms[op] = value
  }
  // [LAW:single-enforcer] A whole-colour filter applies even to separately routed SGR encodings.
  const filter = transforms.colour
  if (filter && filter !== 'preserve') {
    for (const op of vocabulary) {
      const specific = transforms[op]
      if (colourEncoding(op) && specific !== 'strip' && specific !== 'escape') transforms[op] = filter
    }
  }
  return Object.freeze({
    scope: scope ? copyScope(scope) : undefined,
    ...descriptor,
    path,
    role, overlap, formatter: Object.freeze(transforms),
    env: environment,
    observations: Object.freeze(Array.from({length: observations?.length ?? 0}, (_, index) =>
      copyObservation(observations![index]!, vocabulary)))
  })
}
export type WriterFacts = ReturnType<typeof routing>

// [LAW:decomposition] Resolve presentation policy only after all aliases have been reconciled.
export function writerBatch() {
  return {environments: new Map<Target['env'], Environment>(), outputs: new Map<Output, ReturnType<typeof observeOutput>>()}
}

// [LAW:no-ambient-temporal-coupling] Resolve shared sources once within a selection, never across calls.
export function prepareWriter(target: Target, batch?: ReturnType<typeof writerBatch>) {
  const {env, output} = target
  const environment = batch?.environments.get(env) ?? Object.freeze(readEnvironment(env, routingKeys))
  batch?.environments.set(env, environment)
  const descriptor = batch?.outputs.get(output) ?? observeOutput(output)
  batch?.outputs.set(output, descriptor)
  const input = routing(target, environment, descriptor)
  return {input, output, complete: () => presentation(target, input, env)}
}

export function capture(target: Target) {
  return captureTarget(target).input
}

// [LAW:one-source-of-truth] A connection measures dimensions on the same writer whose authority it captured.
export function captureTarget(target: Target) {
  const {inputs, motion = 'auto', glyph = 'auto'} = target
  if (!['always', 'never', 'auto'].includes(motion) || !['unicode', 'ascii', 'auto'].includes(glyph)) {
    throw new TypeError('Invalid presentation intent')
  }
  const {output, complete} = prepareWriter(target)
  const input = Object.freeze({...complete(), motion, glyph,
    inputs: inputs === undefined ? undefined : selectInput(inputs)})
  return {input, output}
}

export type DiagnosticFacts = ReturnType<typeof presentation>

function presentation(target: Target, input: WriterFacts, source: Target['env']) {
  const env = Object.freeze({...input.env, ...readEnvironment(source, presentationKeys)})
  const {depth} = target
  if (depth !== undefined && !['none', 'unknown', 'basic', 'indexed', 'rgb'].includes(depth)) throw new TypeError('Invalid depth')
  const {links, activation = 'unknown', build, terminfo, colour} = target
  if (links !== undefined && !['auto', 'never', 'always'].includes(links)) throw new TypeError('Invalid link intent')
  if (!['unknown', 'unsafe', 'exact'].includes(activation)) throw new TypeError('Invalid activation')
  return Object.freeze({...input, env, depth, activation, links, build: build && copyBuild(build),
    colour: preferences(env, colour, supplied => target.resolveColour?.(supplied)),
    terminfo: terminfo && describeTerminfo(terminfo)})
}
export type Capture = ReturnType<typeof capture>

type EvidenceRule = 'support.present' | 'support.absent' | 'support.missing' | 'support.conflict'
export type Reason<R extends string = EvidenceRule> = Readonly<{rule: R; evidence: readonly number[]}>
export type Reasons<R extends string = EvidenceRule> = readonly [Reason<R>, ...Reason<R>[]]

export function reason<R extends string>(rule: R, evidence: readonly number[] = []): Reason<R> {
  return Object.freeze({rule, evidence: Object.freeze([...evidence])})
}

// [LAW:single-enforcer] Exact sample matching prevents reusing a copy result for another string.
// All indexes refer to the unfiltered capture, including later events.
export function assess(input: WriterFacts, operation: Operation, sample?: string) {
  const before: number[] = [], after: number[] = [], discarded: number[] = [], claims: number[] = []
  let positive = false, negative = false
  input.observations.forEach((item, i) => {
    if (!input.scope || item.operation !== operation || item.sample !== sample || !sameScope(input.scope, item.scope)) {
      discarded.push(i)
    } else if (item.when === 'after') {
      after.push(i)
    } else {
      before.push(i)
      if (item.kind === 'support') {
        claims.push(i)
        if (item.value) positive = true
        else negative = true
      }
    }
  })
  const support = supportOf(positive, negative)
  const rules = {supported: 'support.present', unsupported: 'support.absent',
    conflict: 'support.conflict', unknown: 'support.missing'} as const
  const reasons: Reasons = Object.freeze([reason(rules[support], claims)])
  return Object.freeze({scope: input.scope, operation, support, reasons,
    before: Object.freeze(before), after: Object.freeze(after), discarded: Object.freeze(discarded)})
}
