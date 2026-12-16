import {published, type Citation, type Rule, type Feature, type Conditions} from './facts.js'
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
  return Object.freeze({id, product, feature, version: token, supported, extensionIndex,
    citation: Object.freeze({finding, question, method, evidence}), conditions: Object.freeze(filters)})
}

// [LAW:single-enforcer] Caller rules resolve only through their own explicit finding register.
function extensions({rules, findings}: Extension): Rule[] {
  const byId = new Map(findings.map(c => [c.finding, c]))
  if (byId.size !== findings.length) throw new TypeError('Duplicate finding')
  return rules.map(({finding, ...rule}) => {
    const citation = byId.get(finding)
    if (!citation) throw new TypeError('Missing source for ' + rule.id)
    return {...rule, citation}
  })
}

function measured(subject: Subject, feature: Feature, observation: Measurement) {
  const other = observation.subject
  if (!subject.scope || !other?.scope || !sameScope(subject.scope, other.scope) ||
    observation.feature !== feature || subject.product !== other.product ||
    (subject.variant ?? 'upstream') !== (other.variant ?? 'upstream') ||
    subject.version !== other.version || !conditions.every(k => subject[k] === other[k]) ||
    !observation.source?.trim() || !['supported', 'unsupported', 'conflict', 'unknown'].includes(observation.support)) {
    throw new TypeError('Expected a scoped observation of the same feature and build')
  }
  return Object.freeze({scope: copyScope(other.scope), support: observation.support, source: observation.source})
}

export type Withdrawal = string | Readonly<{rule: string}>

export function catalogue(extension?: Extension, withdrawn: readonly Withdrawal[] = []) {
  const additions = extension ? extensions(extension) : []
  const rules: ReturnType<typeof compile>[] = []
  const builtins = published().map(rule => compile(rule))
  for (const rule of [...builtins, ...additions.map((rule, index) => compile(rule, index))]) {
    for (const earlier of rules) {
      if (earlier.id === rule.id) throw new TypeError('Duplicate rule ' + rule.id)
      if (earlier.product === rule.product && earlier.version === rule.version &&
        earlier.feature === rule.feature && earlier.supported !== rule.supported &&
        compatible(earlier.conditions, rule.conditions)) throw new TypeError('Incompatible overlap ' + rule.id)
    }
    rules.push(rule)
  }
  // [LAW:parse-dont-validate] Resolve selectors once. Preserve the original register for audit.
  const excluded = new Set<string>()
  for (const selector of withdrawn) {
    if (typeof selector === 'string') {
      for (const rule of rules) if (rule.citation.finding === selector) excluded.add(rule.id)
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
    lookup(subject: Subject, feature: Feature, observation?: Measurement) {
      const measurement = observation && measured(subject, feature, observation)
      const direct = measurement?.support ?? 'unknown'
      const version = parseVersion(subject.product, subject.version)
      const applicable = rules.filter(rule => rule.product === subject.product && rule.version === version.exact &&
        (subject.variant ?? 'upstream') === 'upstream' && rule.feature === feature &&
        conditions.every(key => rule.conditions[key] === undefined || rule.conditions[key] === subject[key]))
      const matches = applicable.filter(rule => !excluded.has(rule.id))
      const withdrawn = references(applicable.filter(rule => excluded.has(rule.id)))
      const inferred = supportOf(matches.some(r => r.supported), matches.some(r => !r.supported))
      // [LAW:one-source-of-truth] A measurement governs its own claim. Keep the losing inference visible.
      return Object.freeze({feature, version, inferred, direct, measurement,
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
