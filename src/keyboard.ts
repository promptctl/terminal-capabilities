import type {ProbeResult} from './coordinator.js'
import type {ReplyTiming} from './coordinator.js'

// [LAW:types-are-the-program] A fence carries only host-established ordering facts.
export type KeyboardFence = Readonly<{
  result: ProbeResult
  keyboardWrite: 'complete' | 'unknown'
  pathOrder: 'keyboard-before-da1' | 'unknown' | 'reordered'
  responder: 'same' | 'unknown'
}>

export type KeyboardInterpretation =
  | Readonly<{kind: 'flags'; flags: number; origin: 'ordered'; timing: ReplyTiming}>
  | Readonly<{kind: 'uncertain-origin'; flags: number; timing: ReplyTiming}>
  | Readonly<{kind: 'absent-before-fence'; keyboard: ProbeResult; fence: ProbeResult}>
  | Readonly<{kind: 'unknown'; reason: string; result: ProbeResult}>

function fenceReply(fence: KeyboardFence | undefined) {
  if (!fence || fence.keyboardWrite !== 'complete' || fence.pathOrder !== 'keyboard-before-da1' ||
      fence.responder !== 'same') return
  const result = fence.result
  if (result.kind !== 'reply' || result.key !== 'attributes' || result.reply.kind !== 'attributes' ||
      result.origin !== 'ordered') return
  return result
}

// [LAW:single-enforcer] One interpretation keeps masks, provenance and absence distinct.
export function interpretKeyboard(result: ProbeResult, fence?: KeyboardFence): KeyboardInterpretation {
  if (result.key !== 'keyboard') return Object.freeze({kind: 'unknown', reason: 'wrong-query', result})
  if (result.kind === 'reply') {
    if (result.reply.kind !== 'keyboard') return Object.freeze({kind: 'unknown', reason: 'wrong-reply', result})
    if (result.origin === 'ordered') return Object.freeze({kind: 'flags', flags: result.reply.flags,
      origin: result.origin, timing: result.timing})
    return Object.freeze({kind: 'uncertain-origin', flags: result.reply.flags, timing: result.timing})
  }
  if (result.kind === 'timeout' && result.possibleLateReply) {
    const marker = fenceReply(fence)
    if (marker) return Object.freeze({kind: 'absent-before-fence', keyboard: result, fence: marker})
  }
  return Object.freeze({kind: 'unknown', reason: result.kind, result})
}
