import {capture, copyBuild, type Capture, type Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {keyboardDecisions} from './access.js'
import {selectInput} from './input.js'
import {textDecision} from './decision.js'
import {linkDecision, linkIdentity, type DisplayIdentity} from './links.js'
import {attributeDecision, type NamedLookup} from './underline.js'
import {colourDecision, independent} from './presentation.js'
import {amend, applicable, retain, details, type Correction, type Replacement} from './diagnostics.js'
import {attributes, type Attribute} from './operations.js'

type Catalogue = ReturnType<typeof catalogue>
function decisions(input: Capture, rules: Catalogue, display?: DisplayIdentity, named?: NamedLookup) {
  const text = textDecision(input)
  // [LAW:one-source-of-truth] The display reporting its parser also receives the styled spans.
  const reported = display && !input.build ? linkIdentity(input, display)?.build : undefined
  const recipient = reported ? {...input, build: copyBuild(reported)} : input
  const result = {
    text, hyperlink: linkDecision(input, rules, text, display),
    colour: colourDecision(input, text, rules),
    motion: independent(input, 'motion'),
    glyph: independent(input, 'glyph'),
    ...keyboardDecisions(input)
  }
  for (const operation of attributes()) {
    let cached: ReturnType<typeof attributeDecision> | undefined
    Object.defineProperty(result, operation, {enumerable: true, get() {
      return cached ??= attributeDecision(recipient, operation, text, rules, named)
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
  for (const operation of attributes()) Object.defineProperty(advice, operation, {enumerable: true,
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
  displayIdentity?: DisplayIdentity | undefined
  vtOutput: Capture['vtOutput']
  check<K extends keyof Advice>(operation: K): Advice[K]
  explain<K extends keyof Advice>(operation: K): Explanation<K>
  correctFor(operation: keyof Advice, index: number, replacement: Replacement): Snapshot
  correct(index: number, replacement: Replacement): Snapshot
}>

// [LAW:no-ambient-temporal-coupling] Correcting a claim never recaptures a stream or invokes the resolver.
function evaluate(input: Capture, rules: Catalogue, history: readonly Correction[], first?: Advice,
  display?: DisplayIdentity, named?: NamedLookup): Snapshot {
  const current = decisions(input, rules, display, named)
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
    if (!applicable(current[operation]).has(index)) throw new TypeError('Expected an applicable observation for this decision')
    return correct(index, replacement)
  }
  function correct(index: number, replacement: Replacement) {
    const change = amend(input, index, replacement)
    const edits = retain(Object.values(current), history, change.change)
    return evaluate(change.capture, rules, edits, original, display, named)
  }
  // [LAW:effects-at-boundaries] The local input contains private data. Only explicit reports are for sharing.
  const view = {input, vtOutput: input.vtOutput, check, explain, correct, correctFor}
  Object.defineProperties(view, {input: {enumerable: false},
    displayIdentity: {value: display && Object.freeze({...display}), enumerable: false}})
  return Object.freeze(view)
}

export function fromCapture(input: Capture, rules: Catalogue, display?: DisplayIdentity, named?: NamedLookup) {
  return evaluate(input, rules, [], undefined, display, named)
}

// [LAW:no-ambient-temporal-coupling] Suspension ends the reader lease even if the same renderer resumes.
export function releaseInput(view: Snapshot, rules: Catalogue) {
  return evaluate(Object.freeze({...view.input, inputs: selectInput([])}), rules, [])
}

export function snapshot(target: Target, rules = catalogue()): Snapshot {
  return fromCapture(capture(target), rules)
}

export function check<K extends keyof Advice>(operation: K, target: Target, rules?: Catalogue): Advice[K] {
  return snapshot(target, rules).check(operation)
}
