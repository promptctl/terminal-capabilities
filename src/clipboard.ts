import {effect} from './decision.js'
import type {Capture} from './evidence.js'

export type ClipboardRequest = Readonly<{
  protocol: 52 | 5522
  selection: 'primary' | 'clipboard'
} & (
  {direction: 'write'; bytes: number; limit: number | 'unknown'} |
  {direction: 'read'; channel: 'paired' | 'unpaired' | 'unknown'}
)>

// [LAW:domain-language] E75. An application OSC 52 can end in the server's buffer.
// This describes the unwrapped application route only.
export function tmuxClipboard(setting: 'on' | 'off' | 'external' | 'unknown', ms: boolean | 'unknown') {
  if (setting === 'off' || setting === 'external') return 'blocked'
  if (setting !== 'on' || typeof ms !== 'boolean') return 'unknown'
  return ms ? 'native' : 'consumed'
}

// [LAW:effects-at-boundaries] A decision takes a size, never a selection's data. A grant is directional.
export function planClipboard(input: Capture, request: ClipboardRequest) {
  const {protocol, selection, direction} = request
  if ((protocol !== 52 && protocol !== 5522) || !['clipboard', 'primary'].includes(selection) ||
      !['read', 'write'].includes(direction)) throw new TypeError('Invalid clipboard operation')
  const operation = `clipboard.${protocol}.${selection}.${direction}` as const
  function obstacle() {
    if (request.direction === 'read') return request.channel === 'paired' ? undefined : 'clipboard.return-unavailable'
    const {bytes, limit} = request
    if (!Number.isSafeInteger(bytes) || bytes < 0 || limit !== 'unknown' && (!Number.isSafeInteger(limit) || limit < 0)) {
      throw new TypeError('Invalid clipboard size')
    }
    return limit === 'unknown' ? 'clipboard.limit-unknown' : bytes > limit ? 'clipboard.too-large' : undefined
  }
  const check = effect(input, operation, {block: obstacle(), grant: 'clipboard.permission-required'})
  const action = check.usable ? Object.freeze({kind: 'use', protocol, selection, direction} as const)
    : Object.freeze({kind: 'skip', cause: check.reasons[0].rule} as const)
  return Object.freeze({check, action})
}

export type SelectionResponse = 'empty-frame' | 'silence' | 'denied' | 'unavailable' | 'too-large' |
  'unrelated' | 'cancelled' | 'data' | 'acknowledged' | 'observed-update'

// [LAW:single-enforcer] E32, E76. Only the owner of an authorised request can supply its matched result.
export function clipboardOutcome(response: SelectionResponse) {
  switch (response) {
    case 'empty-frame': return 'ambiguous'
    case 'silence': return 'unknown'
    case 'unrelated': return 'pass-through'
    case 'cancelled': return 'retired'
    case 'denied': case 'unavailable': case 'too-large': case 'data':
    case 'acknowledged': case 'observed-update': return response
    default: throw new TypeError('Unknown clipboard response')
  }
}
