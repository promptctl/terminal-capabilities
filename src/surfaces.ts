import {effect, textDecision} from './decision.js'
import {sameScope, type Capture, type Scope} from './evidence.js'

function skip(cause: string) {
  return Object.freeze({kind: 'skip', cause} as const)
}

// [LAW:verifiable-goals] E67. Even clear can raise a new alert on the wrong handler.
export function planProgress(input: Capture, handler: 'progress-only' | 'collision' | 'unknown' = 'unknown') {
  const block = handler === 'progress-only' ? undefined :
    handler === 'collision' ? 'progress.collision' : 'progress.handler-unknown'
  const update = effect(input, 'progress.update', {block})
  const clear = effect(input, 'progress.clear', {block})
  const failure = [update, clear].find(check => !check.usable)
  function choose() {
    if (!failure) return Object.freeze({kind: 'progress', protocol: '9;4'} as const)
    const text = textDecision(input).advice.action
    if (text.kind === 'reroute') return skip(text.cause)
    return Object.freeze({kind: 'in-band', cause: failure.reasons[0].rule} as const)
  }
  return Object.freeze({update, clear, action: choose()})
}

export type AttentionRequest = Readonly<{
  recipients: number | 'unknown'
  protocol: 'bell' | 9 | 99 | 777
  activate?: boolean
  dismiss?: boolean
  returnPath?: 'paired' | 'unavailable' | 'unknown'
}>

// [LAW:single-enforcer] An outward notice, a reported action and programmatic close have separate evidence.
export function planAttention(input: Capture, request: AttentionRequest) {
  const {protocol, recipients, activate = false, dismiss = false, returnPath} = request
  const operation = protocol === 'bell' ? 'notice.bell' : protocol === 9 ? 'notice.9'
    : protocol === 99 ? 'notice.99' : protocol === 777 ? 'notice.777' : undefined
  if (!operation || typeof activate !== 'boolean' || typeof dismiss !== 'boolean') {
    throw new TypeError('Invalid attention request')
  }
  const block = recipients === 1 ? undefined : 'notice.needs-single-recipient'
  const presentation = effect(input, operation, {block, grant: 'notice.permission-required'})
  const activation = effect(input, 'notice.action', {
    block: returnPath === 'paired' ? undefined : 'notice.return-unavailable'
  })
  const dismissal = effect(input, 'notice.close')
  function choose() {
    if (!presentation.usable) return skip(presentation.reasons[0].rule)
    if ((activate || dismiss) && protocol !== 99) return skip('notice.needs-identifier-protocol')
    if (activate && !activation.usable) return skip(activation.reasons[0].rule)
    if (dismiss && !dismissal.usable) return skip(dismissal.reasons[0].rule)
    return Object.freeze({kind: 'use', protocol, activate, dismiss, needsIdentifier: activate || dismiss} as const)
  }
  return Object.freeze({presentation, activation, dismissal, action: choose()})
}

const surfaces = ['title.set', 'tab.colour', 'badge', 'session.status',
  'cursor.shape', 'cursor.colour', 'pointer.set'] as const
export type Surface = typeof surfaces[number]
export type SavedAppearance = Readonly<{operation: Surface; scope: Scope}>

// [LAW:effects-at-boundaries] The application keeps the actual original and restores it in finally.
export function planAppearance(input: Capture, operation: Surface, saved?: SavedAppearance) {
  if (!surfaces.includes(operation)) throw new TypeError('Invalid appearance operation')
  const set = effect(input, operation)
  const push = operation === 'title.set' ? effect(input, 'title.push')
    : operation === 'pointer.set' ? effect(input, 'pointer.push') : undefined
  const pop = operation === 'title.set' ? effect(input, 'title.pop')
    : operation === 'pointer.set' ? effect(input, 'pointer.pop') : undefined
  const reset = operation === 'title.set' ? effect(input, 'title.reset') : operation === 'pointer.set'
    ? effect(input, 'pointer.reset') : operation === 'cursor.colour' ? effect(input, 'cursor.reset') : undefined
  function choose() {
    if (!set.usable) return skip(set.reasons[0].rule)
    if (saved && saved.operation === operation && input.scope && sameScope(saved.scope, input.scope)) {
      return Object.freeze({kind: 'restore', operation} as const)
    }
    if (push?.usable && pop?.usable) return Object.freeze({kind: 'stack', operation} as const)
    return skip(saved ? 'appearance.original-mismatch' : 'appearance.no-rollback')
  }
  return Object.freeze({set, push, pop, reset, action: choose()})
}
