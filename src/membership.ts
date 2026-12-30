import type {Client, Transmission} from './audience.js'
import {catalogue} from './catalogue.js'
import type {CapabilitySelector, Connection} from './connection.js'
import {selectDelivery, type DeliveryChoice, type Recipient} from './delivery.js'
import {copyScope, reason, sameScope, type Operation, type Scope} from './evidence.js'
import {captureDestination, detectedClient, type DestinationCapture} from './layers.js'
import type {SessionSnapshot} from './session.js'

export type Member = Readonly<{scope: Scope; recipient: Recipient; connection: Connection}>
export type Membership = Readonly<{members: readonly Member[]; complete: boolean}>
export type AudienceWatch = Readonly<{
  update(next: Membership): void
  choose(request: Transmission): DeliveryChoice
  subscribe(notify: () => void): () => void
  close(): void
}>
export type WatchAudience = (initial: Membership) => AudienceWatch

type Identity = Pick<SessionSnapshot, 'attachmentId' | 'input' | 'status' | 'observationSequence'>
type Binding = {
  member: Member
  observed: DestinationCapture
  release: () => void
  sequence: number
  routes: Map<Operation, Client>
}

// [LAW:no-ambient-temporal-coupling] A report can change the choice even if cells and attachment stay fixed.
function membershipSelector(): CapabilitySelector<Identity> {
  return {select({session}) {
    const {attachmentId, input, status, observationSequence} = session
    return {status: 'available', result: {attachmentId, input, status, observationSequence}, reasons: [reason('member.current')]}
  }, equal(a, b) {
    return a.result.attachmentId === b.result.attachmentId && a.result.input === b.result.input &&
      a.result.status === b.result.status && a.result.observationSequence === b.result.observationSequence
  }}
}

export function watchAudience(initial: Membership): AudienceWatch {
  const known = new Map<Connection, Binding>()
  const listeners = new Set<() => void>()
  const pending: Membership[] = []
  const rules = catalogue()
  let order: readonly Connection[] = []
  let revision = 0
  let complete = false, updating = false, closed = false

  function changed() {
    if (updating || closed) return
    const errors = []
    const turn = ++revision
    for (const notify of [...listeners]) {
      if (closed || turn !== revision) break
      if (listeners.has(notify)) {
        try { notify() } catch (error) { errors.push(error) }
      }
    }
    if (errors.length) throw new AggregateError(errors, 'Audience notification failed')
  }

  function retire(connection: Connection, binding: Binding) {
    binding.release()
    known.delete(connection)
    if (connection.current().session.status === 'attached') connection.suspend()
  }

  function reconcile(next: Membership) {
    const {complete: confirmed, members} = next
    const connections = new Set<Connection>(), scopes = new Set<string>()
    const prepared = members.map(({scope: raw, connection, recipient}) => {
      const scope = copyScope(raw)
      const key = JSON.stringify([scope.target, scope.recipient])
      if (connections.has(connection) || scopes.has(key)) throw new TypeError('Duplicate audience member')
      connections.add(connection)
      scopes.add(key)
      const {destination, channel, privateWriter} = recipient
      const member = {scope, connection, recipient: {destination, channel, ...(privateWriter === undefined ? {} : {privateWriter})}}
      const previous = known.get(connection)
      const session = connection.current().session
      if (session.status === 'closed' || scope.generation < session.generation) throw new RangeError('Stale audience attachment')
      const retained = previous?.member.recipient.destination === destination && sameScope(previous.member.scope, scope)
      return {member, previous, session, observed: retained ? previous.observed : captureDestination(destination, scope)}
    })
    let altered = complete !== confirmed || order.length !== prepared.length
    complete = false
    // [LAW:no-ambient-temporal-coupling] A successor callback can feed input as soon as it attaches.
    // [LAW:domain-language] An incomplete enumeration cannot prove a detach.
    if (confirmed === true) for (const [connection, binding] of known) {
      if (!connections.has(connection)) { altered = true; retire(connection, binding) }
    }
    for (const [i, {member, previous, session, observed}] of prepared.entries()) {
      const {connection, recipient} = member
      const replace = session.input !== observed.input || session.status !== 'attached'
      const routeChanged = previous?.observed !== observed || previous.member.recipient.channel !== recipient.channel ||
        previous.member.recipient.privateWriter !== recipient.privateWriter
      altered ||= replace || routeChanged || order[i] !== connection
      try {
        if (replace) {
          if (session.status === 'attached') connection.update({observed})
          else connection.resume({observed})
        }
      } finally {
        // A Connection subscriber can throw after the underlying replacement is committed.
        if (connection.current().session.input === observed.input) {
          const release = previous?.release ?? connection.subscribe(membershipSelector(), changed)
          const reset = routeChanged || replace
          known.set(connection, {member, observed, release, sequence: reset ? -1 : previous!.sequence,
            routes: reset ? new Map() : previous!.routes})
        }
      }
    }
    order = prepared.map(({member}) => member.connection)
    complete = confirmed === true
    return altered
  }

  function update(next: Membership) {
    if (closed) throw new Error('Audience watch is closed')
    pending.push(next)
    if (updating) return
    updating = true
    let altered = false
    const errors = []
    try {
      for (let item = pending.shift(); item && !closed; item = pending.shift()) altered = reconcile(item) || altered
    } catch (error) {
      complete = false
      pending.length = 0
      errors.push(error)
    } finally {
      updating = false
    }
    try {
      if (closed) cleanup()
      else if (altered || errors.length) changed()
    } catch (error) { errors.push(error) }
    if (errors.length === 1) throw errors[0]
    if (errors.length) throw new AggregateError(errors, 'Audience update failed')
  }

  function choose(request: Transmission): DeliveryChoice {
    return selectDelivery(request, operation => {
      if (updating || closed || !complete) return {complete: false, members: []}
      const current = order.map(connection => ({binding: known.get(connection)!, session: connection.current().session}))
      const ready = current.every(({binding, session}) => session.status === 'attached' && binding.observed.input === session.input)
      return {complete: ready, members: ready ? current.map(({binding, session}) => {
        if (session.observationSequence !== binding.sequence) {
          binding.routes.clear()
          binding.sequence = session.observationSequence
        }
        const {channel, privateWriter} = binding.member.recipient
        let client = binding.routes.get(operation)
        if (!client) {
          client = detectedClient(binding.observed, operation, channel, rules, session)
          binding.routes.set(operation, client)
        }
        return {client, privateWriter}
      }) : []}
    })
  }

  function cleanup() {
    listeners.clear()
    const errors = []
    for (const [connection, binding] of known) {
      try { retire(connection, binding) } catch (error) { errors.push(error) }
    }
    if (errors.length) throw new AggregateError(errors, 'Audience attachment cleanup failed')
  }

  try {
    update(initial)
  } catch (error) {
    try { cleanup() } catch (cleanupError) {
      throw new AggregateError([error, cleanupError], 'Audience start failed')
    }
    throw error
  }
  return Object.freeze({update, choose, subscribe(notify) {
    if (closed) throw new Error('Audience watch is closed')
    listeners.add(notify)
    return () => listeners.delete(notify)
  }, close() {
    if (closed) return
    closed = true
    complete = false
    pending.length = 0
    if (!updating) cleanup()
  }})
}
