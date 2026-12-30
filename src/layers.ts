import {assess, captureTarget, copyBuild, copyScope, reason, type Capture, type Target, type Scope, type Operation, type Reasons, type Support} from './evidence.js'
import {interactive} from './decision.js'
import {catalogue} from './catalogue.js'
import {linkIdentity} from './links.js'
import {fromCapture, type Snapshot} from './snapshot.js'
import {tracePath, type Path} from './routes.js'
import {copyLayer, latestIdentity, reports, type LayerObservation} from './relays.js'
import {asksForReply, operations, routedStyle} from './operations.js'
import {planAudience, type Client} from './audience.js'
import type {SessionSnapshot} from './session.js'
import type {Reply} from './replies.js'
import type {Build} from './versions.js'

export type Destination = Readonly<{
  writer: Target & {path?: never}
  localPlatform?: string
  /** Ordered from writer to display. Include an unknown entry for each gap. */
  layers: readonly LayerObservation[]
  end?: Path['end']
  display?: Readonly<{build?: Build; replies?: readonly Reply[]}>
}>

type Rules = ReturnType<typeof catalogue>
type Evidence = DestinationCapture['evidence']
export type Delivery = Readonly<{
  path: Path
  input: Capture
  evidence: Evidence
  view: Snapshot
  trace: ReturnType<typeof tracePath>
  endpoint: Support
  /** Native responder. A wrapped request targets the outer display instead. */
  responder: number | 'display' | 'unknown'
  reasons: Reasons<string>
  client(channel: Client['channel']): Client
  plan(payload: Uint8Array, channel?: Client['channel']): ReturnType<typeof planAudience>
}>
export type DetectDelivery = (destination: Destination, operation: Operation, rules?: Rules) => Delivery

// [LAW:domain-language] Process hints, relay reports and the receiving terminal describe different subjects.
export type DestinationCapture = ReturnType<typeof captureDestination>
export function captureDestination({writer, localPlatform, layers, display, end = 'display'}: Destination, scope?: Scope) {
  if (!Array.isArray(layers) || (end !== 'display' && end !== 'unknown')) throw new TypeError('Invalid path')
  const {input: base, output} = captureTarget(writer)
  const hops = Object.freeze(Array.from(layers, copyLayer))
  const path = Object.freeze({hops, end})
  const replies = reports(display?.replies)
  const identity = latestIdentity(replies)
  const report = identity === undefined ? undefined : {source: 'probe', at: hops.length, identity} as const
  const declared = display?.build
  const build = declared ? copyBuild(declared) : base.build
  const {TERM_PROGRAM: program, TERM_PROGRAM_VERSION: version, ...rest} = base.env
  const env = hops.length || end === 'unknown' ? Object.freeze(rest) : base.env
  const input = Object.freeze({...base, env, build, path, scope: scope ? copyScope(scope) : base.scope})
  const selected = linkIdentity(input, report)
  const evidence = Object.freeze({localPlatform, hint: Object.freeze({program, version}), hops,
    display: Object.freeze({source: selected?.source ?? 'unknown', replies,
      build: selected?.build && copyBuild(selected.build)})})
  return Object.freeze({input, output, report: report && Object.freeze(report), evidence})
}

// [LAW:one-source-of-truth] Keep parser support separate from what survived the path.
function receiving(operation: Operation, evidence: Evidence, rules: Rules): Support {
  const {build, replies} = evidence.display
  if (operation === 'text') return 'supported'
  if (operation === 'cursor.query') {
    if (replies.some(r => r.kind === 'cursor') ||
        build?.product === 'xterm.js' && build.version === '6.0.0' && build.variant === 'upstream') return 'supported'
  }
  if (!build) return 'unknown'
  if (operation === 'hyperlink') return rules.lookup(build, 'osc8.parser').inferred
  return routedStyle(operation) ? rules.lookup(build, operation).inferred : 'unknown'
}

export function detectedClient({input, evidence}: DestinationCapture, operation: Operation, channel: Client['channel'],
    rules: Rules, view?: SessionSnapshot): Client {
  const support = assess(input, operation).support
  const end = input.path.end === 'display' ? input.path.hops.length : undefined
  // [LAW:domain-language] read() can fall back to an unbound report at the same slot.
  const cursor = operation === 'cursor.query' && end !== undefined ? view?.read({kind: 'cursor'}, end) : undefined
  const endpoint = support !== 'unknown' ? support : operation === 'hyperlink' && view
    ? view.check('hyperlink').support : cursor && cursor.responder === end
      ? 'supported' : receiving(operation, evidence, rules)
  return Object.freeze({input, endpoint, channel, detection: Object.freeze({operation, rules})})
}

export function detectDelivery(destination: Destination, operation: Operation, rules = catalogue()): Delivery {
  if (!operations().includes(operation)) throw new TypeError('Invalid operation')
  const observed = captureDestination(destination)
  const {input, report, evidence} = observed
  const {path} = input
  const view = fromCapture(input, rules, report)
  const facts = assess(input, operation)
  const defaultClient = detectedClient(observed, operation, 'unknown', rules)
  const {endpoint} = defaultClient
  const trace = tracePath(input, operation, rules)
  const responder = !interactive(input) ? 'unknown' : trace.outcome === 'answered' && typeof trace.at === 'number' ? trace.at :
    trace.outcome === 'delivered' && asksForReply(operation) && endpoint === 'supported' ? 'display' : 'unknown'
  const reasons: Reasons<string> = Object.freeze([reason('path.' + trace.outcome), reason('endpoint.' + endpoint),
    reason('identity.' + evidence.display.source), ...facts.reasons] as const)
  const client = (channel: Client['channel']) => Object.freeze({...defaultClient, channel})
  function plan(payload: Uint8Array, channel: Client['channel'] = 'unknown') {
    return planAudience({operation, payload, reply: asksForReply(operation) ? 'required' : 'none'}, [client(channel)], true, rules)
  }
  const result: Delivery = {path, trace, input, evidence, view, endpoint, responder, reasons, client, plan}
  // [LAW:effects-at-boundaries] Raw host identities stay accessible to the caller only by explicit selection.
  for (const name of ['path', 'input', 'evidence']) Object.defineProperty(result, name, {enumerable: false})
  return Object.freeze(result)
}
