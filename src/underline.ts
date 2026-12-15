import {context, display} from './decision.js'
import {reason, type Capture, type Reasons} from './evidence.js'

// [LAW:domain-language] Smulx describes an encoding. Even a coloured mark leaves its shape open (F55).
export function underlineDecision(input: Capture) {
  const operation = 'underline.curly'
  const {facts, active, delivery, blocks} = context(input, operation)
  if (!display(input)) blocks.push(reason('sink.redirected'))
  if (active.some(item => item.kind === 'preference' && item.value === 'never')) blocks.push(reason('operation.disabled'))
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...facts.reasons] as const) : facts.reasons

  function fallback() {
    const text = context(input, 'text')
    const blocked = text.blocks.length || text.facts.support === 'unsupported' || text.facts.support === 'conflict'
    return Object.freeze({kind: 'fallback', text: blocked ? 'reroute' : 'plain', cause: reasons[0].rule} as const)
  }
  const action = !blocks.length && facts.support === 'supported'
    ? Object.freeze({kind: 'use', encoding: operation} as const) : fallback()
  return {facts, delivery, advice: Object.freeze({operation, support: facts.support, reasons, action} as const)}
}
