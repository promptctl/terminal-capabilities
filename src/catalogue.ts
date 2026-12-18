import {lineEffects, published, type Citation, type Rule, type Feature, type Conditions} from './facts.js'
import {parseVersion, type Build} from './versions.js'
import {copyScope, sameScope, supportOf, type Scope, type Support} from './scope.js'

export type Subject = Build & Conditions & {readonly scope?: Scope}
export type Measurement = Readonly<{
  subject: Subject & {scope: Scope}
  feature: Feature
  support: Support
  source: string
}>
export type Extension = Readonly<{
  findings: readonly Citation[]
  rules: readonly (Omit<Rule, 'citation'> & {readonly finding: string})[]
}>
const conditions = ['binary', 'profile', 'platform', 'setting', 'request', 'featureActive'] as const

function compatible(a: Conditions, b: Conditions): boolean {
  return conditions.every(key => a[key] === undefined || b[key] === undefined || a[key] === b[key])
}

// [LAW:parse-dont-validate] Freeze the normalized point and its provenance together.
function compile(rule: Rule, extensionIndex?: number) {
  const {id, product, feature, version, citation, supported} = rule
  const token = parseVersion(product, version).exact
  if (!id?.trim() || !token || typeof supported !== 'boolean' || !feature) {
    throw new TypeError('Rule requires identity, claim and exact product version')
  }
  const {finding, question, method, evidence} = citation ?? {}
  if (![finding, question, method, evidence].every(value => typeof value === 'string' && value.trim())) {
    throw new TypeError('Rule requires a sourced finding, question, method and evidence')
  }
  const filters = {...rule.conditions}
  for (const key of Object.keys(filters)) {
    if (!conditions.some(k => k === key && filters[k] !== undefined && ['string', 'boolean'].includes(typeof filters[k]))) {
      throw new TypeError('Invalid condition ' + key)
    }
  }
  const {effect} = rule
  if (effect !== undefined && (typeof effect !== 'string' || !Object.hasOwn(lineEffects, effect) ||
    lineEffects[effect][0] !== feature || lineEffects[effect][1] !== supported)) {
    throw new TypeError('Incompatible operation effect')
  }
  return Object.freeze({id, product, feature, version: token, supported, extensionIndex, ...(effect && {effect}),
    citation: Object.freeze({finding, question, method, evidence}), conditions: Object.freeze(filters)})
}

// [LAW:single-enforcer] Caller rules resolve only through their own explicit finding register.
function extensions({rules, findings}: Extension): Rule[] {
  const byId = new Map(findings.map(({finding, question, method, evidence}) =>
    [finding, {finding, question, method, evidence}] as const))
  if (byId.size !== findings.length) throw new TypeError('Duplicate finding')
  return rules.map(({finding, ...rule}) => {
    const citation = byId.get(finding)
    if (!citation) throw new TypeError('Missing source for ' + rule.id)
    return {...rule, citation}
  })
}

// [LAW:no-ambient-temporal-coupling] An adapter may read live settings. All candidates see one sample.
function sample(input: Subject) {
  const {product, variant = 'upstream', version, scope} = input
  const filters = new Map(conditions.map(key => [key, input[key]] as const))
  return {product, variant, version, scope: scope && copyScope(scope), filters}
}

function measured(input: Subject, subject: ReturnType<typeof sample>, feature: Feature, observation: Measurement) {
  const {subject: point, support, source} = observation
  const other = input === point ? subject : sample(point)
  if (!subject.scope || !other.scope || !sameScope(subject.scope, other.scope) ||
    observation.feature !== feature || subject.product !== other.product ||
    subject.variant !== other.variant || subject.version !== other.version ||
    !conditions.every(k => subject.filters.get(k) === other.filters.get(k)) ||
    !source?.trim() || !['supported', 'unsupported', 'conflict', 'unknown'].includes(support)) {
    throw new TypeError('Expected a scoped observation of the same feature and build')
  }
  return Object.freeze({scope: other.scope, support, source})
}

export type Withdrawal = string | Readonly<{rule: string}>

export function catalogue(extension?: Extension, withdrawn: readonly Withdrawal[] = []) {
  const additions = extension ? extensions(extension) : []
  const rules: ReturnType<typeof compile>[] = []
  const builtins = published().map(rule => compile(rule))
  for (const rule of [...builtins, ...additions.map((rule, index) => compile(rule, index))]) {
    for (const earlier of rules) {
      if (earlier.id === rule.id) throw new TypeError('Duplicate rule ' + rule.id)
      // [LAW:single-enforcer] Compatible rules may refine an omitted effect but cannot disagree on one.
      if (earlier.product === rule.product && earlier.version === rule.version &&
        earlier.feature === rule.feature && (earlier.supported !== rule.supported ||
          earlier.effect && rule.effect && earlier.effect !== rule.effect) &&
        compatible(earlier.conditions, rule.conditions)) throw new TypeError('Incompatible overlap ' + rule.id)
    }
    rules.push(rule)
  }
  // [LAW:parse-dont-validate] Resolve selectors once. Preserve the original register for audit.
  const excluded = new Set<string>()
  if (!Array.isArray(withdrawn)) throw new TypeError('Expected an array of withdrawals')
  for (let i = 0; i < withdrawn.length; i++) {
    const selector: Withdrawal = withdrawn[i]
    if (typeof selector === 'string') {
      const group = rules.filter(rule => rule.citation.finding === selector)
      if (!group.length) throw new TypeError('Unknown finding for withdrawal')
      for (const rule of group) excluded.add(rule.id)
    } else {
      const id = selector?.rule
      if (!rules.some(rule => rule.id === id)) throw new TypeError('Unknown rule for withdrawal')
      excluded.add(id)
    }
  }
  return Object.freeze({
    rulesFor(finding: string) {
      return Object.freeze(rules.filter(r => r.citation.finding === finding))
    },
    lookup(input: Subject, feature: Feature, observation?: Measurement) {
      const subject = sample(input)
      const measurement = observation && measured(input, subject, feature, observation)
      const direct = measurement?.support ?? 'unknown'
      const version = parseVersion(subject.product, subject.version)
      const applicable = rules.filter(rule => rule.product === subject.product && rule.version === version.exact &&
        subject.variant === 'upstream' && rule.feature === feature &&
        conditions.every(key => rule.conditions[key] === undefined || rule.conditions[key] === subject.filters.get(key)))
      const matches = applicable.filter(rule => !excluded.has(rule.id))
      const withdrawn = references(applicable.filter(rule => excluded.has(rule.id)))
      const inferred = supportOf(matches.some(r => r.supported), matches.some(r => !r.supported))
      // [LAW:one-source-of-truth] A measurement governs its own claim. Keep the losing inference visible.
      // [LAW:one-source-of-truth] Overlap was checked at construction. Only surviving rules can supply the effect.
      const effect = matches.find(rule => rule.effect)?.effect
      return Object.freeze({feature, version, inferred, direct, measurement, effect,
        support: direct === 'unknown' ? inferred : direct,
        disagreement: direct !== 'unknown' && inferred !== 'unknown' && direct !== inferred,
        withdrawn, matches: Object.freeze(matches)})
    }
  })
}

export function references(matches: readonly ReturnType<typeof compile>[]) {
  // [LAW:domain-language] Extension positions identify caller rules without logging their free-form IDs.
  const rules = matches.map(rule => rule.extensionIndex === undefined
    ? Object.freeze({origin: 'published', id: rule.id, citation: rule.citation} as const)
    : Object.freeze({origin: 'caller', index: rule.extensionIndex} as const))
  return Object.freeze(rules)
}
