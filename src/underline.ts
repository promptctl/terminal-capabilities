import {context, display, type textDecision} from './decision.js'
import {reason, type Capture, type Reasons} from './evidence.js'
import type {Attribute} from './operations.js'

const fancyUnderlines: readonly Attribute[] = [
  'underline.double', 'underline.curly', 'underline.dotted', 'underline.dashed'
]

function assessment(input: Capture, operation: Attribute) {
  const result = context(input, operation)
  const {facts, active, delivery, blocks} = result
  if (!display(input)) blocks.push(reason('sink.redirected'))
  if (active.some(item => item.kind === 'preference' && item.value === 'never' ||
      item.kind === 'state' && item.value === 'disabled')) {
    blocks.push(reason('operation.disabled'))
  }
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...facts.reasons] as const) : facts.reasons
  return {...result, reasons, usable: blocks.length === 0 && facts.support === 'supported'}
}

// [LAW:single-enforcer] Each text attribute uses its own scoped support and delivery evidence.
export function attributeDecision<K extends Attribute>(input: Capture, operation: K,
  text: ReturnType<typeof textDecision>['advice']) {
  const {facts, delivery, usable, reasons} = assessment(input, operation)
  const cause = reasons[0].rule

  const action = text.action.kind === 'reroute'
    ? Object.freeze({kind: 'fallback', text: 'reroute', cause: text.action.cause} as const)
    : usable
    ? Object.freeze({kind: 'use', encoding: operation} as const)
    : fancyUnderlines.includes(operation) && assessment(input, 'underline.single').usable
      ? Object.freeze({kind: 'fallback', text: 'underline.single', cause} as const)
      : Object.freeze({kind: 'fallback', text: 'plain', cause} as const)
  return {facts, delivery, advice: Object.freeze({operation, support: facts.support, reasons, action} as const)}
}
