import {published, type Rule, type Feature, type Conditions} from './facts.js'
import {parseVersion, type Build} from './versions.js'
import {supportOf, type Support} from './evidence.js'

export type Subject = Build & Conditions
const conditions = ['binary', 'profile', 'platform', 'setting', 'request', 'featureActive'] as const

function compatible(a: Conditions, b: Conditions): boolean {
  return conditions.every(key => a[key] === undefined || b[key] === undefined || a[key] === b[key])
}

// [LAW:parse-dont-validate] Freeze the normalized point and its provenance together.
function compile(rule: Rule) {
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
  return Object.freeze({id, product, feature, version: token, supported,
    citation: Object.freeze({finding, question, method, evidence}), conditions: Object.freeze(filters)})
}

export function catalogue(additions: readonly Rule[] = [], withdrawn: readonly string[] = []) {
  const rules: ReturnType<typeof compile>[] = []
  for (const rule of [...published(), ...additions].map(compile)) {
    for (const earlier of rules) {
      if (earlier.id === rule.id) throw new TypeError('Duplicate rule ' + rule.id)
      if (earlier.product === rule.product && earlier.version === rule.version &&
        earlier.feature === rule.feature && earlier.supported !== rule.supported &&
        compatible(earlier.conditions, rule.conditions)) throw new TypeError('Incompatible overlap ' + rule.id)
    }
    rules.push(rule)
  }
  const active = rules.filter(rule => !withdrawn.includes(rule.citation.finding))
  return Object.freeze({
    rulesFor(finding: string) {
      return Object.freeze(rules.filter(r => r.citation.finding === finding))
    },
    lookup(subject: Subject, feature: Feature, direct: Support = 'unknown') {
      const version = parseVersion(subject.product, subject.version)
      const matches = active.filter(rule => rule.product === subject.product && rule.version === version.exact &&
        (subject.variant ?? 'upstream') === 'upstream' && rule.feature === feature &&
        conditions.every(key => rule.conditions[key] === undefined || rule.conditions[key] === subject[key]))
      const inferred = supportOf(matches.some(r => r.supported), matches.some(r => !r.supported))
      // [LAW:one-source-of-truth] A measurement governs its own claim. Keep the losing inference visible.
      return Object.freeze({feature, version, inferred, direct,
        support: direct === 'unknown' ? inferred : direct,
        disagreement: direct !== 'unknown' && inferred !== 'unknown' && direct !== inferred,
        matches: Object.freeze(matches)})
    }
  })
}
