import {capture, type Capture, type Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {keyboardDecisions} from './access.js'
import {selectInput} from './input.js'
import {textDecision} from './decision.js'
import {linkDecision} from './links.js'
import {attributeDecision} from './underline.js'
import {colourDecision, independent} from './presentation.js'
import {amend, consulted, details, type Correction, type Replacement} from './diagnostics.js'
import {attributes, type Attribute} from './operations.js'

type Catalogue = ReturnType<typeof catalogue>
function decisions(input: Capture, rules: Catalogue) {
  const text = textDecision(input)
  const result = {
    text, hyperlink: linkDecision(input, rules, text),
    colour: colourDecision(input, text),
    motion: independent(input, 'motion'),
    glyph: independent(input, 'glyph'),
    ...keyboardDecisions(input)
  }
  for (const operation of attributes) {
    let cached: ReturnType<typeof attributeDecision> | undefined
    Object.defineProperty(result, operation, {enumerable: true, get() {
      return cached ??= attributeDecision(input, operation, text)
    }})
  }
  return result as typeof result & {[K in Attribute]: ReturnType<typeof attributeDecision<K>>}
}

type Decisions = ReturnType<typeof decisions>
export type Advice = {[K in keyof Decisions]: Decisions[K]['advice']}
function adviceOf(results: Decisions): Advice {
  const advice = {text: results.text.advice, hyperlink: results.hyperlink.advice, colour: results.colour.advice,
    motion: results.motion.advice, glyph: results.glyph.advice, 'input.line': results['input.line'].advice,
    'input.raw': results['input.raw'].advice}
  for (const operation of attributes) Object.defineProperty(advice, operation, {enumerable: true,
    get: () => results[operation].advice})
  return advice as Advice
}

export type Explanation<K extends keyof Advice> = ReturnType<typeof details> & Readonly<{
  delivery: Decisions[K]['delivery']
  advice: Advice[K]
  original: Advice[K]
}>
export type Snapshot = Readonly<{
  input: Capture
  check<K extends keyof Advice>(operation: K): Advice[K]
  explain<K extends keyof Advice>(operation: K): Explanation<K>
  correctFor(operation: keyof Advice, index: number, replacement: Replacement): Snapshot
  correct(index: number, replacement: Replacement): Snapshot
}>

// [LAW:no-ambient-temporal-coupling] Correcting a claim never recaptures a stream or invokes the resolver.
function evaluate(input: Capture, rules: Catalogue, history: readonly Correction[], first?: Advice): Snapshot {
  const current = decisions(input, rules)
  const advice = adviceOf(current)
  const original = first ?? advice
  function check<K extends keyof Advice>(operation: K): Advice[K] {
    if (!Object.hasOwn(current, operation)) throw new TypeError('Unknown operation')
    return advice[operation]
  }
  function explain<K extends keyof Advice>(operation: K): Explanation<K> {
    const advice = check(operation)
    const parser = operation === 'hyperlink' ? current.hyperlink.parser : undefined
    return Object.freeze({...details(input, current[operation], parser, history),
      delivery: current[operation].delivery, advice, original: original[operation]})
  }
  function correctFor(operation: keyof Advice, index: number, replacement: Replacement) {
    check(operation)
    if (!consulted(current[operation]).before.has(index)) throw new TypeError('Expected an applicable observation for this decision')
    return correct(index, replacement)
  }
  function correct(index: number, replacement: Replacement) {
    const change = amend(input, index, replacement)
    const affected = Object.values(current).filter(decision => consulted(decision).before.has(index))
      .map(decision => decision.facts.operation)
    return evaluate(change.capture, rules, [...history, {...change.change, affected}], original)
  }
  // [LAW:effects-at-boundaries] The local input contains private data. Only explicit reports are for sharing.
  const view = {input, check, explain, correct, correctFor}
  Object.defineProperty(view, 'input', {enumerable: false})
  return Object.freeze(view)
}

// [LAW:no-ambient-temporal-coupling] Suspension ends the reader lease even if the same renderer resumes.
export function releaseInput(view: Snapshot) {
  return evaluate(Object.freeze({...view.input, inputs: selectInput([])}), catalogue(), [])
}

export function snapshot(target: Target, rules = catalogue()): Snapshot {
  return evaluate(capture(target), rules, [])
}

export function check<K extends keyof Advice>(operation: K, target: Target, rules?: Catalogue): Advice[K] {
  return snapshot(target, rules).check(operation)
}
