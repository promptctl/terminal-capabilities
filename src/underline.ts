import {context, display, type textDecision} from './decision.js'
import {reason, type Capture, type Reasons} from './evidence.js'
import {carriesText, type Attribute} from './operations.js'

const fancyUnderlines: readonly Attribute[] = [
  'underline.double', 'underline.curly', 'underline.dotted', 'underline.dashed'
]

function assessment(input: Capture, operation: Attribute) {
  const result = context(input, operation)
  const {facts, checkEnabled, delivery, blocks} = result
  if (!display(input)) blocks.push(reason('sink.redirected'))
  checkEnabled()
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...facts.reasons] as const) : facts.reasons
  return {...result, reasons, usable: blocks.length === 0 && facts.support === 'supported'}
}

// [LAW:single-enforcer] Each text attribute uses its own scoped support and delivery evidence.
export function attributeDecision<K extends Attribute>(input: Capture, operation: K,
  text: ReturnType<typeof textDecision>) {
  const {facts, delivery, usable, reasons} = assessment(input, operation)
  const cause = reasons[0].rule

  // [LAW:one-source-of-truth] A label may fail before trying any simpler line. Keep even a rejected attempt.
  const label = carriesText(operation) ? text.advice.action : undefined
  const single = !usable && label?.kind === 'write' && fancyUnderlines.includes(operation)
    ? assessment(input, 'underline.single') : undefined
  const related = single ? [text, single] : label ? [text] : []
  const action = label?.kind === 'reroute'
    ? Object.freeze({kind: 'fallback', text: 'reroute', cause: label.cause} as const)
    : usable
    ? Object.freeze({kind: 'use', encoding: operation} as const)
    : single?.usable
      ? Object.freeze({kind: 'fallback', text: 'underline.single', cause} as const)
      : Object.freeze({kind: 'fallback', text: 'plain', cause} as const)
  return {facts, delivery, related, advice: Object.freeze({operation, support: facts.support, reasons, action} as const)}
}
