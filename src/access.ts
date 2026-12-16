import {assess, reason, type Capture, type Reasons} from './evidence.js'

type Selection = NonNullable<Capture['inputs']>
function chosen<T extends Selection['raw' | 'line']>(item: T | undefined): item is Extract<T, {kind: 'use'}> {
  return item?.kind === 'use'
}

// [LAW:one-way-deps] Output routing and display support say nothing about a separately opened reader.
function access<M extends 'line' | 'raw'>(input: Capture, mode: M) {
  const operation = `input.${mode}` as const
  const selected = input.inputs?.[mode]
  const facts = assess(input, operation)
  const grants: number[] = [], denials: number[] = []
  for (const index of facts.before) {
    const item = input.observations[index]!
    if (item.kind === 'permission' && item.value === 'allow') grants.push(index)
    if ((item.kind === 'permission' && item.value === 'deny') ||
        (item.kind === 'state' && item.value === 'disabled') ||
        (item.kind === 'preference' && item.value === 'never')) denials.push(index)
  }
  const delivery = input.inputs
  // [LAW:single-enforcer] A declaration can describe a host dispatcher, never override a measured refusal.
  const refused = denials.length ? reason('input.denied', denials) :
    facts.support === 'unsupported' || facts.support === 'conflict' ? facts.reasons[0] :
    selected?.kind === 'decline' ? reason(selected.cause) :
    !selected && (!grants.length || facts.support !== 'supported') ? reason('input.grant-required') : undefined
  const binding = chosen(selected) ? selected : Object.freeze({kind: 'declared'} as const)
  const lead = refused ?? reason('input.' + (binding.kind === 'use' ? binding.mode : 'declared'), grants)
  const reasons: Reasons<string> = Object.freeze(lead === facts.reasons[0] ? [lead] as const : [lead, ...facts.reasons] as const)
  const action = refused ? Object.freeze({kind: 'decline', cause: lead.rule} as const)
    : Object.freeze({kind: 'use', encoding: operation, binding} as const)
  return {facts, delivery, advice: Object.freeze({operation, support: facts.support, reasons, action})}
}

export function keyboardDecisions(input: Capture) {
  const line = access(input, 'line')
  const raw = access(input, 'raw')
  const choice = raw.advice.action
  if (choice.kind === 'use') {
    const advice = Object.freeze({...raw.advice, action: choice})
    return {'input.line': line, 'input.raw': {...raw, advice}}
  }
  const cooked = line.advice.action
  const action = cooked.kind === 'use'
    ? Object.freeze({kind: 'fallback', text: 'cooked', binding: cooked.binding, cause: choice.cause} as const)
    : Object.freeze({kind: 'fallback', text: 'unavailable', cause: choice.cause} as const)
  const related = [{facts: line.facts, reasons: line.advice.reasons, usable: cooked.kind === 'use'}]
  return {'input.line': line, 'input.raw': {...raw, related, advice: Object.freeze({...raw.advice, action})}}
}
