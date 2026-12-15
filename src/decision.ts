import {tracePath} from './routes.js'
import {assess, reason, type Capture, type Operation, type Reason} from './evidence.js'

// [LAW:one-source-of-truth] A declared writer kind is more specific than its TTY hint.
export function display(input: Capture) {
  const {kind, isTTY} = input.output
  return kind === 'browser' || kind === 'tty' || (!kind && isTTY === true)
}

export function context(input: Capture, operation: Operation, sample?: string) {
  const facts = assess(input, operation, sample)
  const active = facts.before.map(i => input.observations[i]!)
  const transform = input.formatter[operation] ?? 'preserve'
  // [LAW:single-enforcer] A shared machine recipient constrains plain text too, before styling.
  const blocks: Reason<string>[] = []
  if (input.overlap === 'machine') blocks.push(reason('sink.shared-machine'))
  if (input.role === 'machine') blocks.push(reason('sink.machine'))
  if (transform !== 'preserve') blocks.push(reason('formatter.' + transform))
  // [LAW:single-enforcer] Only uncertainty can be crossed by an operation's explicit force policy.
  const delivery = tracePath(input, operation)
  if (delivery.at !== 'formatter' && delivery.outcome !== 'delivered' && delivery.outcome !== 'unknown') {
    blocks.push(reason('path.' + delivery.outcome))
  }
  for (const [position, item] of active.entries()) {
    if (item.kind === 'permission' && item.value === 'deny') {
      blocks.push(reason('permission.denied', [facts.before[position]!]))
    }
  }
  return {facts, active, blocks, delivery}
}
