import {queryBytes} from './replies.js'
import {effectiveClient, measured} from './relays.js'
import {tmuxGate, tmuxLink} from './tmux.js'
import {linkPolicy} from './links.js'
import {catalogue} from './catalogue.js'
import type {Capture, Operation, Support} from './evidence.js'
import {context, interactive, machineReason, probeRefusal, textDecision} from './decision.js'
import {asksForReply, carriesText} from './operations.js'
import {copyForwarder, tracePath, type Forwarder, type Hop} from './routes.js'

export type Client = Readonly<{
  input: Capture
  endpoint: Support
  /** Derived clients retain the operation and catalogue used for their endpoint. */
  detection?: Readonly<{operation: Operation; rules: ReturnType<typeof catalogue>}>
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
export type FrameSize = Readonly<{bytes: number; escapes: number; containsST: boolean}>
export function measureFrame(bytes: Uint8Array): FrameSize {
  if (!(bytes instanceof Uint8Array) || !bytes.length) throw new TypeError('Expected nonempty bytes')
  let escapes = 0, terminated = false
  for (let i = 0; i < bytes.length; ++i) {
    if (bytes[i] === 27) {
      escapes++
      if (bytes[i + 1] === 92) terminated = true
    }
    if (bytes[i] === 156) terminated = true
  }
  return Object.freeze({bytes: bytes.length, escapes, containsST: terminated})
}

type Envelope = Readonly<{at: number; kind: Forwarder['kind']; size: number; limit: number;
  reason: ReturnType<typeof gate> | 'nested-terminator' | 'size-limit'}>

function wrap(hop: Hop, operation: Operation, hops: readonly Hop[], rules?: ReturnType<typeof catalogue>): Forwarder | 'unknown' {
  if (hop.kind === 'layer') return hop.forward ?? 'unknown'
  if (!('limit' in hop) || hop.limit === undefined) return 'unknown'
  const {limit} = hop
  // E158c covers only these frames. A different operation needs its own control.
  if (operation !== 'hyperlink' && operation !== 'cursor.query') return 'unknown'
  if (hop.kind === 'screen' && measured(hop)) {
    return {kind: 'screen', limit, enabled: hop.passthrough ?? 'unknown'}
  }
  if (hop.kind !== 'tmux') return 'unknown'
  const client = effectiveClient(hop)
  const {allowPassthrough, visible, term} = client
  // [LAW:verifiable-goals] Only the Screen pair was measured with nested tmux.
  if (hops.length > 1) {
    const other = hops[0] === hop ? hops[1] : hops[0]
    if (hops.length !== 2 || other?.kind !== 'screen' || 'profile' in other || !measured(other) ||
        term !== (hops[0] === hop ? 'screen.xterm-256color' : 'xterm-256color')) return 'unknown'
  } else if (term !== 'xterm-256color') return 'unknown'
  if (operation === 'hyperlink' && term === 'xterm-256color') {
    const candidate = tmuxLink(client, rules).wrapped
    if (candidate.support === 'supported') return {kind: 'tmux', limit, setting: 'on', visible: true}
    if (candidate.support !== 'unsupported' || allowPassthrough !== 'off') return 'unknown'
  }
  if (!measured(hop)) return 'unknown'
  return {kind: 'tmux', limit, setting: allowPassthrough === 'on' || allowPassthrough === 'off' ?
    allowPassthrough : 'unknown', visible: visible ?? 'unknown'}
}

function envelopes(shape: FrameSize, hops: readonly (Forwarder | 'unknown')[], refusal?: string) {
  const steps: Envelope[] = []
  function result(reason: string, at?: number) {
    const ordered = Object.freeze(steps.reverse())
    const failed = reason === 'open' ? ordered.find(s => s.reason !== 'open') : undefined
    return Object.freeze({reason: failed?.reason ?? reason, at: failed?.at ?? at, steps: ordered})
  }
  if (refusal) return result(refusal)
  let {bytes: length, escapes, containsST: terminated} = shape
  if (!Number.isSafeInteger(length) || length < 1 || !Number.isSafeInteger(escapes) ||
      escapes < 0 || escapes > length || typeof terminated !== 'boolean') throw new TypeError('Invalid framing counts')
  // [LAW:domain-language] The nearest layer removes the last envelope applied by the writer.
  for (let at = hops.length - 1; at >= 0; --at) {
    const layer = hops[at]!
    if (layer === 'unknown') return result('wrapper.unknown', at)
    let reason: Envelope['reason'] = gate(layer)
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
    steps.push(Object.freeze({at, kind: layer.kind, size: length, limit: layer.limit, reason}))
    terminated = true
  }
  return result('open')
}

export function measureEnvelope(frame: FrameSize, hops: readonly (Forwarder | 'unknown')[]) {
  return envelopes(frame, Array.from(hops, h => h === 'unknown' ? h : copyForwarder(h)))
}

// [LAW:domain-language] A DCS envelope requires a VT writer even for a printable payload.
function forwarding(input: Capture, shape: FrameSize, operation: Operation, rules?: ReturnType<typeof catalogue>) {
  const {path, vtOutput} = input
  const formatter = input.formatter[operation]
  const hops = typeof path === 'object' && 'hops' in path ? path.hops : []
  const refusal = vtOutput?.action === 'literal' ? vtOutput.rule
    : formatter && formatter !== 'preserve' ? 'formatter.' + formatter
    : !hops.length ? 'no-wrapper' : typeof path !== 'object' || !('end' in path) || path.end !== 'display'
      ? 'endpoint.unknown' : undefined
  return envelopes(shape, hops.map(hop => wrap(hop, operation, hops, rules)), refusal)
}

// [LAW:single-enforcer] The session can save a known outer CPR only on an eligible wrapped path.
export function forwardsCursor(input: Capture) {
  return interactive(input) && forwarding(input, measureFrame(queryBytes({kind: 'cursor'})), 'cursor.query').reason === 'open'
}

// [LAW:domain-language] A broadcast needs one representation. Independent per-client successes may differ.
export function planAudience(request: Transmission, clients: readonly Client[], complete: boolean, rules?: ReturnType<typeof catalogue>) {
  const {operation, payload, reply} = request
  if (!(payload instanceof Uint8Array) || !payload.length || !['required', 'none'].includes(reply)) {
    throw new TypeError('Expected nonempty bytes and reply requirement')
  }
  const shape = measureFrame(payload)
  const query = asksForReply(operation) || reply === 'required'
  // [LAW:single-enforcer] Neither a wrapper nor a native route overrides a refusal of visible text.
  const needsText = carriesText(operation)
  const linkRules = operation === 'hyperlink' ? rules ?? catalogue() : undefined
  const routes = clients.map(({input, endpoint, channel, detection}, index) => {
    // [LAW:one-source-of-truth] A client carries the same rules which established its endpoint.
    const active = detection?.rules ?? linkRules ?? rules
    const decision = needsText ? textDecision(input) : undefined
    const link = operation === 'hyperlink' ? linkPolicy(input, active!, endpoint) : undefined
    const cursor = operation === 'cursor.query' ? context(input, operation, undefined, active) : undefined
    cursor?.checkEnabled()
    const native = operation === 'text' ? decision!.delivery : link?.delivery ?? cursor?.delivery ?? tracePath(input, operation, active)
    const opaque = forwarding(input, shape, operation, active)
    const direct = native.outcome === 'delivered' && native.steps.every(s => s.kind === 'native')
    const paired = channel === 'paired'
    const text = decision?.advice.action
    const refusal = (query ? probeRefusal(input) : machineReason(input)?.rule) ?? native.writer ?? link?.restriction
      ?? (query && !interactive(input) ? 'sink.noninteractive' : undefined)
      ?? cursor?.blocks.find(b => b !== cursor.pathBlock)?.rule
    const reason = text?.kind === 'reroute' ? text.cause : refusal ?? (endpoint !== 'supported' ? 'endpoint.' + endpoint
      : query && !paired ? 'return.unpaired' : direct || opaque.reason === 'open' ? 'eligible' : 'unreachable')
    return Object.freeze({index, text, generation: input.scope?.generation, native, opaque, direct, paired, reason})
  })
  const audience = Object.freeze(routes)
  const finish = (action: 'native' | 'wrapped' | 'text' | 'decline', reason: string) =>
    Object.freeze({action, reason, audience})
  // [LAW:domain-language] Transport observations cannot replace clipboard grants or reversible mode ownership.
  if (clients.some(c => c.detection && c.detection.operation !== operation)) return finish('decline', 'operation.mismatch')
  if (operation !== 'hyperlink' && operation !== 'text' && operation !== 'cursor.query' &&
      clients.some(c => c.detection)) return finish('decline', 'operation.policy-required')
  if (complete !== true || !routes.length) return finish('decline', 'audience.unknown')
  // [LAW:single-enforcer] E14 has multiple return paths with no sender ID at the pane.
  if (query && routes.length > 1) return finish('decline', 'return.ambiguous')
  const selected = selectRepresentation(routes, query)
  return finish(selected.action, selected.reason)
}

type Choice = 'native' | 'wrapped' | 'text' | 'decline'
type Route = ReturnType<typeof planAudience>['audience'][number]

// [LAW:single-enforcer] The same representation rules apply to a broadcast and an exclusive writer.
export function selectRepresentation(routes: readonly Route[], query: boolean): {action: Choice; reason: string} {
  const finish = (action: Choice, reason: string) => ({action, reason})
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
