import {context} from './decision.js'
import type {Capture, Operation} from './evidence.js'

// [LAW:domain-language] F61 allows a successful copy with uncertain visual order and glyphs.
export function planText(input: Capture, sample: string, critical?: {ascii: string}) {
  if (typeof sample !== 'string' || (critical !== undefined &&
    (typeof critical.ascii !== 'string' || !/^[ -~]+$/.test(critical.ascii)))) {
    throw new TypeError('Expected a text sample and an optional printable ASCII substitute')
  }
  const inspect = (operation: Extract<Operation, `text.${string}`>) => {
    const {facts, delivery, blocks} = context(input, operation, sample)
    return Object.freeze({...facts, delivery, blocks: Object.freeze(blocks),
      usable: !blocks.length && facts.support === 'supported' && delivery.outcome === 'delivered'})
  }
  const decode = inspect('text.decode'), glyph = inspect('text.glyph')
  const text = context(input, 'text')
  const general = context(input, 'glyph')
  // [LAW:effects-at-boundaries] The caller explicitly identifies a replaceable symbol. Preserve prose.
  function choose() {
    if (text.blocks.length || ['unsupported', 'conflict'].includes(text.facts.support)) {
      return Object.freeze({kind: 'reroute', cause: text.blocks[0]?.rule ?? text.facts.reasons[0].rule} as const)
    }
    if (critical) {
      const disabled = general.active.some(item => item.kind === 'preference' && item.value === 'never')
      const cause = input.glyph === 'ascii' || disabled ? 'glyph.ascii'
        : general.blocks[0]?.rule ?? (['unsupported', 'conflict'].includes(general.facts.support) ? 'glyph.unavailable'
          : !decode.usable ? 'text.decode' : !glyph.usable ? 'text.glyph' : undefined)
      if (cause) return Object.freeze({kind: 'ascii', text: critical.ascii, cause} as const)
    }
    return Object.freeze({kind: 'preserve', text: sample} as const)
  }
  return Object.freeze({decode, glyph, shaping: inspect('text.shaping'), bidi: inspect('text.bidi'),
    selection: inspect('text.selection'), copy: inspect('text.copy'), action: choose()})
}
