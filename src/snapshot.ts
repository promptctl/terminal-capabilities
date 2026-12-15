import {capture, type Capture, type Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {linkDecision} from './links.js'
import {colourDecision, independent} from './presentation.js'

function decisions(input: Capture, rules: ReturnType<typeof catalogue>) {
  return {
    hyperlink: linkDecision(input, rules).advice,
    colour: colourDecision(input),
    motion: independent(input, 'motion'),
    glyph: independent(input, 'glyph'),
    'input.raw': independent(input, 'input.raw')
  }
}
export type Advice = ReturnType<typeof decisions>

// [LAW:no-ambient-temporal-coupling] A snapshot owns the evidence for every subsequent check.
export function snapshot(target: Target, rules = catalogue()) {
  const input = capture(target)
  const answers = decisions(input, rules)
  function check<K extends keyof Advice>(operation: K): Advice[K] {
    if (!Object.hasOwn(answers, operation)) throw new TypeError('Unknown operation')
    return answers[operation]
  }
  return Object.freeze({input, check})
}

export function check<K extends keyof Advice>(operation: K, target: Target, rules?: ReturnType<typeof catalogue>): Advice[K] {
  return snapshot(target, rules).check(operation)
}
