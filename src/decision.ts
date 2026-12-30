import type {catalogue} from './catalogue.js'
import {tracePath} from './routes.js'
import {assess, reason, type Capture, type WriterFacts, type Operation, type Reason, type Reasons} from './evidence.js'

// [LAW:one-source-of-truth] A declared writer kind is more specific than its TTY hint.
export function display(input: WriterFacts) {
  // [LAW:single-enforcer] An output-only recording can carry SGR without being an interactive display.
  if (input.outputOnly) return false
  if (input.vtOutput?.rule === 'vt.widget') return true
  const {kind, isTTY} = input.output
  return kind === 'browser' || kind === 'tty' || (!kind && isTTY === true)
}

// [LAW:single-enforcer] A TTY behind a pager may carry styles without a usable return channel.
export function interactive(input: WriterFacts) {
  return display(input) && !input.pager
}

export function machineReason(input: WriterFacts) {
  return input.overlap === 'machine' ? reason('sink.shared-machine')
    : input.role === 'machine' ? reason('sink.machine') : undefined
}

// [LAW:single-enforcer] Neither an output-only replay destination nor a machine record is a query channel.
export function probeRefusal(input: WriterFacts) {
  const writer = input.vtOutput
  return machineReason(input)?.rule ?? (writer && writer.status !== 'enabled' ? writer.rule : undefined)
}

export function context(input: WriterFacts, operation: Operation, sample?: string, rules?: ReturnType<typeof catalogue>) {
  const facts = assess(input, operation, sample)
  const active = facts.before.map(i => input.observations[i]!)
  const transform = input.formatter[operation] ?? 'preserve'
  // [LAW:single-enforcer] A shared machine recipient constrains plain text too, before styling.
  const blocks: Reason<string>[] = []
  const machine = machineReason(input)
  if (machine) blocks.push(machine)
  if (transform !== 'preserve') blocks.push(reason('formatter.' + transform))
  // [LAW:single-enforcer] Only uncertainty can be crossed by an operation's explicit force policy.
  const delivery = tracePath(input, operation, rules)
  if (delivery.writer) blocks.push(reason(delivery.writer))
  // [LAW:domain-language] A declared palette answer ends the query at that layer, independently of writes.
  const localAnswer = (operation === 'palette.query' || operation === 'cursor.query') && delivery.outcome === 'answered'
  const pathBlock = !localAnswer && typeof delivery.at === 'number' && delivery.outcome !== 'delivered' && delivery.outcome !== 'unknown'
    ? reason('path.' + delivery.outcome) : undefined
  if (pathBlock) blocks.push(pathBlock)
  for (const [position, item] of active.entries()) {
    if (item.kind === 'permission' && item.value === 'deny') {
      blocks.push(reason('permission.denied', [facts.before[position]!]))
    }
  }
  // [LAW:single-enforcer] Mode acquisition can use initially disabled state. A preference still applies.
  function checkEnabled(policy: 'both' | 'preference' | 'state' = 'both') {
    const disabled = facts.before.filter(i => {
      const item = input.observations[i]!
      return policy !== 'state' && item.kind === 'preference' && item.value === 'never' ||
        policy !== 'preference' && item.kind === 'state' && item.value === 'disabled'
    })
    if (disabled.length) blocks.push(reason('operation.disabled', disabled))
  }
  return {facts, active, blocks, delivery, checkEnabled, pathBlock}
}

// [LAW:single-enforcer] Scoped support, an interactive destination and a usable path precede a host effect.
export function effect(input: Capture, operation: Operation, options: {block?: string | undefined; grant?: string | undefined; initialState?: boolean; packet?: ReturnType<typeof tracePath>} = {}) {
  const {facts, delivery: route, blocks, checkEnabled} = context(input, operation)
  // [LAW:domain-language] An effect inside a measured packet shares that packet's path.
  const delivery = options.packet && route.outcome === 'unknown' && typeof route.at === 'number' && !route.writer ?
    Object.freeze({...options.packet, operation}) : route
  if (options.block) blocks.push(reason(options.block))
  if (!interactive(input)) blocks.push(reason('sink.noninteractive'))
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  checkEnabled(options.initialState ? 'preference' : 'both')
  const grants = facts.before.filter(i => {
    const item = input.observations[i]!
    return item.kind === 'permission' && item.value === 'allow'
  })
  if (options.grant && !grants.length) blocks.push(reason(options.grant))
  const evidence: Reasons<string> = grants.length
    ? Object.freeze([...facts.reasons, reason('permission.allowed', grants)] as const) : facts.reasons
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...evidence] as const) : evidence
  const blocked = !!blocks.length || facts.support === 'unsupported' || facts.support === 'conflict'
  return Object.freeze({...facts, delivery, reasons, blocked, usable: !blocks.length && facts.support === 'supported'})
}

// [LAW:single-enforcer] F82. Plain text needs no feature advertisement. A known refusal still applies.
export function textDecision(input: WriterFacts, isolation?: Reason<string>) {
  const {facts, delivery, blocks, checkEnabled} = context(input, 'text')
  if (isolation) blocks.unshift(isolation)
  checkEnabled()
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...facts.reasons] as const) : facts.reasons
  // [LAW:types-are-the-program] A rejected writer cannot supply a write action, even after narrowing.
  const {support} = facts
  const base = {operation: 'text', reasons} as const
  const advice = (support === 'supported' || support === 'unknown') && !blocks.length
    ? Object.freeze({...base, support, action: Object.freeze({kind: 'write'} as const)})
    : Object.freeze({...base, support, action: Object.freeze({kind: 'reroute', cause: reasons[0].rule} as const)})
  return {facts, delivery, advice, reasons, usable: advice.action.kind === 'write'}
}
