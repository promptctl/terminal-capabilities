import {references, type catalogue} from './catalogue.js'
import {decodeHex, type Reply} from './replies.js'
import {context, display, type textDecision} from './decision.js'
import {reason, type Capture, type Reasons} from './evidence.js'
import {canSimplify, carriesText, isLine, isSelective, isShape, type Attribute, type LineOperation, type Emphasis, type SelectiveReset} from './operations.js'

type Rules = ReturnType<typeof catalogue>
export type NamedLookup = (name: string) => Extract<Reply, {kind: 'capability'}> | undefined

// [LAW:parse-dont-validate] Match the actual SGR templates. No expansion or execution of provider strings.
const templates: Partial<Record<Emphasis | SelectiveReset, readonly [string, string]>> = {
  bold: ['bold', '1'], faint: ['dim', '2'], italic: ['sitm', '3'], 'italic.reset': ['ritm', '23'],
  inverse: ['rev', '7'], strike: ['smxx', '9'], 'strike.reset': ['rmxx', '29']
}

function encoding(name: string, value: unknown, sgr?: string) {
  if (typeof value !== 'string') return false
  const control = value.replace(/^\\[Ee]/, '\x1b')
  if (sgr) return control === '\x1b[' + sgr + 'm'
  return control === (name === 'smul' ? '\x1b[4m' : '\x1b[4:%p1%dm')
}

function infer(input: Capture, operation: LineOperation | Emphasis | SelectiveReset, rules: Rules, named?: NamedLookup) {
  const template = isSelective(operation) && templates[operation]
  const names = template ? [template[0]] : !isShape(operation) ? [] : operation === 'underline.single' ? ['smul', 'Smulx'] : ['Smulx']
  const entry = input.terminfo
  // [LAW:domain-language] TERM binds the local database. A remote answer is bound by the session.
  const local = entry && input.env.TERM === entry.term ? names.find(name => {
    const item = entry.lookup(name, 'string').result
    return item.status === 'value' && encoding(name, item.value, template ? template[1] : undefined)
  }) : undefined
  const remote = names.find(name => {
    const answer = named?.(name)
    if (answer?.status !== 'value') return false
    const bytes = decodeHex(answer.valueHex)
    return encoding(name, bytes, template ? template[1] : undefined)
  })
  const point = input.build && rules.lookup(input.build, operation)
  const measured = point?.inferred ?? 'unknown'
  // [LAW:domain-language] A template suggests an encoding. It cannot reverse a measured rejection.
  const support = measured !== 'unknown' ? measured : local || remote ? 'supported' : 'unknown'
  // [LAW:one-source-of-truth] Withdrawing the measured build point also withdraws its observed side effect.
  const reset = point?.effect === 'stored-white' || point?.effect === 'hidden-retains-colour' ? point.effect : undefined
  return Object.freeze({support, reset, local, remote, rules: references(point?.matches ?? []),
    withdrawn: point?.withdrawn ?? references([])})
}

function assessment(input: Capture, operation: Attribute, rules: Rules, named?: NamedLookup) {
  const result = context(input, operation, undefined, rules)
  const {facts, checkEnabled, delivery, blocks} = result
  const inference = isLine(operation) || isSelective(operation) ? infer(input, operation, rules, named) : undefined
  // [LAW:single-enforcer] A scoped measurement or conflict outranks a general encoder hint.
  const support = facts.support === 'unknown' && inference ? inference.support : facts.support
  if (!display(input)) blocks.push(reason('sink.redirected'))
  checkEnabled()
  // [LAW:single-enforcer] A colour opt-out suppresses new tint, never cleanup or the shape itself.
  if (operation === 'underline.colour' && input.colour.requested === 'never') blocks.push(reason('colour.disabled'))
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  const source = inference?.rules.length ? 'build.' + inference.support :
    inference?.remote ? 'reply.' + inference.remote : inference?.local ? 'terminfo.' + inference.local : undefined
  const evidence = source && facts.support === 'unknown' ? [reason(source), ...facts.reasons] as const : facts.reasons
  const reasons: Reasons<string> = blocks.length ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...evidence] as const)
    : Object.freeze(evidence)
  return {...result, reasons, support, inference, usable: blocks.length === 0 && support === 'supported'}
}

// [LAW:single-enforcer] Each text attribute uses its own scoped support and delivery evidence.
export function attributeDecision<K extends Attribute>(input: Capture, operation: K,
  text: ReturnType<typeof textDecision>, rules: Rules, named?: NamedLookup) {
  const {facts, delivery, usable, reasons, inference, support} = assessment(input, operation, rules, named)
  const cause = reasons[0].rule

  // [LAW:one-source-of-truth] A label may fail before trying any simpler line. Keep even a rejected attempt.
  const label = carriesText(operation) ? text.advice.action : undefined
  const single = !usable && label?.kind === 'write' && canSimplify(operation)
    ? assessment(input, 'underline.single', rules, named) : undefined
  const related = single ? [text, single] : label ? [text] : []
  const action = label?.kind === 'reroute'
    ? Object.freeze({kind: 'fallback', text: 'reroute', cause: label.cause} as const)
    : usable
    ? Object.freeze({kind: 'use', encoding: operation} as const)
    : single?.usable
      ? Object.freeze({kind: 'fallback', text: 'underline.single', cause} as const)
      : Object.freeze({kind: 'fallback', text: 'plain', cause} as const)
  return {facts, delivery, related, advice: Object.freeze({operation, support, reasons, action, inference} as const)}
}
