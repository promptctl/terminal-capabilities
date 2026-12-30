import {planAudience, selectRepresentation, type Client, type Transmission} from './audience.js'
import {catalogue} from './catalogue.js'
import {reason, type Reasons} from './evidence.js'
import {captureDestination, detectedClient, type Destination} from './layers.js'
import {asksForReply, operations} from './operations.js'
import type {Forwarder} from './routes.js'

export type Recipient = Readonly<{
  destination: Destination
  channel: 'paired' | 'unpaired' | 'unknown'
  /** Index of an independently addressed writer in the host's table. */
  privateWriter?: number
}>
export type Audience = Readonly<{members: readonly Recipient[]; complete: boolean}>

type Representation = Readonly<
  | {encoding: 'native' | 'text'}
  | {encoding: 'wrapped'; wrappers: readonly Forwarder['kind'][]}
>
type Write = Readonly<{index: number} & Representation>
type Action = Readonly<
  | ({kind: 'common'} & Representation)
  | {kind: 'private'; writes: readonly Write[]}
  | {kind: 'decline'}
>

export type DeliveryChoice = Readonly<{
  action: Action
  reasons: Reasons<string>
  /** Diagnostics in audience order. They carry no host writer or attachment identities. */
  members: readonly Readonly<{
    reason: string
    wrapper: string
    included: boolean
    privateWriterReason?: string
  }>[]
}>

type Assessed = ReturnType<typeof planAudience>['audience'][number]
type Encoding = ReturnType<typeof selectRepresentation>['action']

function representation(encoding: Encoding, route: Assessed): Representation | undefined {
  if (encoding === 'decline') return
  if (encoding === 'wrapped') return {encoding, wrappers: Object.freeze(route.opaque.steps.map(step => step.kind))}
  return {encoding}
}

export type ChooseDelivery = (request: Transmission, audience: Audience, rules?: ReturnType<typeof catalogue>) => DeliveryChoice

export function chooseDelivery(request: Transmission, audience: Audience, rules = catalogue()): DeliveryChoice {
  return selectDelivery(request, operation => ({complete: audience.complete,
    members: audience.members.map(({destination, channel, privateWriter}) => ({
      client: detectedClient(captureDestination(destination), operation, channel, rules), privateWriter
    }))}))
}

type Candidate = Readonly<{client: Client; privateWriter?: number | undefined}>
export function selectDelivery(request: Transmission,
    candidates: (operation: Transmission['operation']) => {complete: boolean; members: readonly Candidate[]}): DeliveryChoice {
  // [LAW:no-ambient-temporal-coupling] A destination resolver can call host code during capture.
  const {operation, reply, payload} = request
  if (!(payload instanceof Uint8Array)) throw new TypeError('Expected transmission bytes')
  const captured = {operation, reply, payload: Uint8Array.from(payload)}
  if (!operations().includes(operation)) throw new TypeError('Invalid operation')
  const {complete, members} = candidates(operation)
  const common = planAudience(captured, members.map(member => member.client), complete)
  const routes = common.audience
  const omissions = new Map<number, string>()
  function finish(action: Action, lead: string, included: ReadonlySet<number> = new Set()): DeliveryChoice {
    const result = {action: Object.freeze(action), reasons: Object.freeze([reason(lead)] as const),
      members: Object.freeze(routes.map((route, i) => Object.freeze({reason: route.reason, wrapper: route.opaque.reason,
        included: action.kind === 'common' || included.has(i),
        ...(action.kind !== 'common' && omissions.has(i) && {privateWriterReason: omissions.get(i)!})})))}
    // [LAW:effects-at-boundaries] A private writer slot is actionable local data.
    if (action.kind === 'private') Object.defineProperty(result, 'action', {enumerable: false})
    return Object.freeze(result)
  }
  if (!routes.length || complete !== true) return finish({kind: 'decline'}, common.reason)
  const shared = representation(common.action, routes[0]!)
  const query = asksForReply(operation) || reply === 'required'
  if (query || operation !== 'hyperlink' && operation !== 'text' ||
      shared && shared.encoding !== 'text') {
    return shared ? finish({kind: 'common', ...shared}, common.reason) : finish({kind: 'decline'}, common.reason)
  }

  const counts = new Map<number, number>()
  for (const {privateWriter} of members) {
    if (privateWriter !== undefined) counts.set(privateWriter, (counts.get(privateWriter) ?? 0) + 1)
  }
  const writes: Write[] = []
  const included = new Set<number>()
  for (const [i, route] of routes.entries()) {
    const index = members[i]!.privateWriter
    if (index === undefined || !Number.isSafeInteger(index) || index < 0 || counts.get(index) !== 1) {
      omissions.set(i, index === undefined ? 'private.writer-missing'
        : !Number.isSafeInteger(index) || index < 0 ? 'private.writer-invalid' : 'private.writer-conflict')
      continue
    }
    const selected = representation(selectRepresentation([route], false).action, route)
    if (selected) {
      included.add(i)
      writes.push(Object.freeze({index, ...selected}))
    }
  }
  // [LAW:domain-language] Keep a complete text broadcast unless private delivery covers the same recipients.
  const all = writes.length === routes.length
  if (writes.length && (!shared || all && writes.some(write => write.encoding !== 'text'))) {
    return finish({kind: 'private', writes: Object.freeze(writes)}, all ? 'private.all' : 'private.partial', included)
  }
  return shared ? finish({kind: 'common', ...shared}, common.reason) : finish({kind: 'decline'}, common.reason)
}
