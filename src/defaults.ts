import type {SessionSnapshot} from './session.js'

// [LAW:domain-language] A pane can answer without an attached display. A writer slot alone names neither.
export function readDefaults(view: SessionSnapshot, at = 0) {
  function sample(selector: 10 | 11) {
    const reading = view.read({kind: 'colour', selector}, at)
    if (reading?.reply.kind !== 'colour') return Object.freeze({status: 'unknown', reason: 'missing'} as const)
    if (reading.responder !== at) return Object.freeze({status: 'unknown', reason: 'unattributed'} as const)
    const {rgb} = reading.reply
    // [LAW:types-are-the-program] Retain the reported digits. Channel width describes the reply, not display precision.
    const bits = Object.freeze([4 * rgb[0].length, 4 * rgb[1].length, 4 * rgb[2].length] as const)
    return Object.freeze({status: 'reported', source: reading.source, rgb, bits, timing: reading.timing} as const)
  }
  return Object.freeze({scope: view.input.scope, generation: view.generation, at,
    foreground: sample(10), background: sample(11)})
}
