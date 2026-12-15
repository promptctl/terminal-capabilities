import {effect} from './decision.js'
import type {Capture} from './evidence.js'

// [LAW:domain-language] The caller supplies its role and any observed exit status, never a directory.
export type LifecycleRequest = Readonly<{
  protocol: 133 | 633
  owner: 'shell' | 'integration' | 'ordinary' | 'unknown'
  emitter: 'sole' | 'duplicate' | 'unknown'
  exitStatus?: number
}>

export function planLifecycle(input: Capture, {protocol, owner, emitter, exitStatus}: LifecycleRequest) {
  if ((protocol !== 133 && protocol !== 633) || !['shell', 'integration', 'ordinary', 'unknown'].includes(owner) ||
      !['sole', 'duplicate', 'unknown'].includes(emitter)) throw new TypeError('Invalid shell integration request')
  if (exitStatus !== undefined && (!Number.isSafeInteger(exitStatus) || exitStatus < 0)) {
    throw new TypeError('Invalid command exit status')
  }

  // [LAW:single-enforcer] A pane can consume boundaries while OSC 7 travels on. Check each operation.
  function decide<T extends {kind: 'use'}>(operation: 'shell.133' | 'shell.633' | 'shell.cwd', use: T) {
    const current = owner === 'shell' || owner === 'integration'
    const block = !current ? 'shell.not-owner' : operation === 'shell.cwd' || emitter === 'sole' ? undefined
      : emitter === 'duplicate' ? 'shell.duplicate-emitter' : 'shell.emitter-unknown'
    const grant = operation === 'shell.cwd' ? 'shell.cwd-grant-required' : undefined
    const {support, delivery, reasons, usable} = effect(input, operation, {grant, block})
    const action = usable ? Object.freeze(use) : Object.freeze({kind: 'skip', cause: reasons[0].rule} as const)
    return Object.freeze({operation, support, delivery, reasons, action})
  }

  // [LAW:effects-at-boundaries] Return only the selected protocol and scoped reason indexes.
  return Object.freeze({
    marks: decide(protocol === 133 ? 'shell.133' : 'shell.633',
      {kind: 'use', protocol, ...(exitStatus === undefined ? {} : {exitStatus})} as const),
    cwd: decide('shell.cwd', {kind: 'use', protocol: 7} as const)
  })
}
