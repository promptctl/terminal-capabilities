import {capture, type Target} from './evidence.js'
import {catalogue} from './catalogue.js'
import {linkDecision} from './links.js'

// [LAW:no-ambient-temporal-coupling] A snapshot owns the evidence for every subsequent check.
export function snapshot(target: Target, rules = catalogue()) {
  const input = capture(target)
  const link = linkDecision(input, rules)
  function check(operation: 'hyperlink') {
    if (operation !== 'hyperlink') throw new TypeError('Unknown operation')
    return link.advice
  }
  return Object.freeze({input, check})
}

export function check(operation: 'hyperlink', target: Target, rules?: ReturnType<typeof catalogue>) {
  return snapshot(target, rules).check(operation)
}
