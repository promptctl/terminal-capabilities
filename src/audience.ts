import {tmuxGate} from './tmux.js'
import {linkPolicy} from './links.js'
import {catalogue} from './catalogue.js'
import type {Capture, Operation, Support} from './evidence.js'
import {machineReason, probeRefusal, textDecision} from './decision.js'
import {asksForReply, carriesText} from './operations.js'
import {tracePath, type Forwarder} from './routes.js'

export type Client = Readonly<{
  input: Capture
  endpoint: Support
  channel: 'paired' | 'unpaired' | 'unknown'
}>
export type Transmission = Readonly<{
  operation: Operation
  payload: Uint8Array
  reply: 'required' | 'none'
}>

// [LAW:one-source-of-truth] tmux applies visibility only to 'on'. Native redrawing never uses this gate.
export function gate(layer: Forwarder) {
  if (layer.kind === 'screen') return layer.enabled === 'unknown' ? 'gate.unknown'
    : layer.enabled ? 'open' : 'gate.off'
  return tmuxGate(layer.setting, layer.visible)
}

// [LAW:effects-at-boundaries] Count framing overhead without retaining payloads or producing terminal output.
function measure(bytes: Uint8Array) {
  let escapes = 0, terminated = false
  for (let i = 0; i < bytes.length; ++i) {
    if (bytes[i] === 27) {
      escapes++
      if (bytes[i + 1] === 92) terminated = true
    }
    if (bytes[i] === 156) terminated = true
  }
  return {length: bytes.length, escapes, terminated}
}

type Envelope = Readonly<{at: number; kind: Forwarder['kind']; size: number;
  reason: ReturnType<typeof gate> | 'nested-terminator' | 'size-limit'}>

function forwarding(input: Capture, shape: ReturnType<typeof measure>, delivery: ReturnType<typeof tracePath>) {
  const {operation} = delivery
  const {path} = input
  const steps: Envelope[] = []
  function result(reason: string, at?: number) {
    const ordered = Object.freeze(steps.reverse())
    const failed = reason === 'open' ? ordered.find(s => s.reason !== 'open') : undefined
    return Object.freeze({reason: failed?.reason ?? reason, at: failed?.at ?? at, steps: ordered})
  }
  // [LAW:domain-language] A DCS envelope itself requires a VT writer even when the payload does not.
  if (input.vtOutput?.action === 'literal') return result(input.vtOutput.rule)
  const formatter = input.formatter[operation]
  if (formatter && formatter !== 'preserve') return result('formatter.' + formatter)
  if (typeof path !== 'object' || !('hops' in path) || !path.hops.length) return result('no-wrapper')
  if (path.end !== 'display') return result('endpoint.unknown')
  let {length, escapes, terminated} = shape
  // [LAW:domain-language] The nearest layer removes the last envelope applied by the writer.
  for (let at = path.hops.length - 1; at >= 0; --at) {
    const hop = path.hops[at]!
    // [LAW:composability] Even a native-capable client may need its measured wrapper for a shared write.
    const layer = hop.kind === 'layer' ? hop.forward :
      'client' in hop && path.hops.length === 1 && hop.limit !== undefined &&
      delivery.steps[at]?.tmux?.wrapped.support === 'supported'
        ? {kind: 'tmux', limit: hop.limit} as const : undefined
    if (!layer) return result('wrapper.unknown', at)
    let reason: Envelope['reason'] = 'visible' in layer || layer.kind === 'screen' ? gate(layer) : 'open'
    if (layer.kind === 'tmux') {
      length += 9 + escapes
      escapes = 2 * escapes + 2
    } else {
      if (terminated && reason === 'open') reason = 'nested-terminator'
      length += 4
      escapes += 2
    }
    if (length > layer.limit && reason === 'open') reason = 'size-limit'
    if (!Number.isSafeInteger(length)) return result('size-limit', at)
    steps.push(Object.freeze({at, kind: layer.kind, size: length, reason}))
    terminated = true
  }
  return result('open')
}

// [LAW:domain-language] A broadcast needs one representation. Independent per-client successes may differ.
export function planAudience(request: Transmission, clients: readonly Client[], complete: boolean, rules?: ReturnType<typeof catalogue>) {
  const {operation, payload, reply} = request
  if (!(payload instanceof Uint8Array) || !payload.length || !['required', 'none'].includes(reply)) {
    throw new TypeError('Expected nonempty bytes and reply requirement')
  }
  const shape = measure(payload)
  const query = asksForReply(operation) || reply === 'required'
  // [LAW:single-enforcer] Neither a wrapper nor a native route overrides a refusal of visible text.
  const needsText = carriesText(operation)
  const linkRules = operation === 'hyperlink' ? rules ?? catalogue() : undefined
  const routes = clients.map(({input, endpoint, channel}, index) => {
    const decision = needsText ? textDecision(input) : undefined
    const link = linkRules && linkPolicy(input, linkRules, endpoint)
    const native = operation === 'text' ? decision!.delivery : link?.delivery ?? tracePath(input, operation, rules)
    const opaque = forwarding(input, shape, native)
    const direct = native.outcome === 'delivered' && native.steps.every(s => s.kind === 'native')
    const paired = channel === 'paired'
    const text = decision?.advice.action
    const refusal = (query ? probeRefusal(input) : machineReason(input)?.rule) ?? native.writer ?? link?.restriction
    const reason = text?.kind === 'reroute' ? text.cause : refusal ?? (endpoint !== 'supported' ? 'endpoint.' + endpoint
      : query && !paired ? 'return.unpaired' : direct || opaque.reason === 'open' ? 'eligible' : 'unreachable')
    return Object.freeze({index, text, generation: input.scope?.generation, native, opaque, direct, paired, reason})
  })
  const audience = Object.freeze(routes)
  const finish = (action: 'native' | 'wrapped' | 'text' | 'decline', reason: string) =>
    Object.freeze({action, reason, audience})
  if (complete !== true || !routes.length) return finish('decline', 'audience.unknown')
  // [LAW:single-enforcer] E14 has multiple return paths with no sender ID at the pane.
  if (query && routes.length > 1) return finish('decline', 'return.ambiguous')
  const failed = routes.find(r => r.reason !== 'eligible')
  if (!failed) {
    if (routes.every(r => r.direct)) return finish('native', 'common.native')
    const signature = routes[0]!.opaque.steps.map(s => s.kind).join('/')
    if (routes.every(r => r.opaque.reason === 'open' && r.opaque.steps.map(s => s.kind).join('/') === signature)) {
      return finish('wrapped', 'common.wrapped')
    }
  }
  const plain = !query && routes.every(r => r.native.alternatives.some(a =>
    a.operation === 'text' && a.outcome === 'delivered') && r.text?.kind === 'write')
  return finish(plain ? 'text' : 'decline', failed?.reason ?? 'no-common-encoding')
}
