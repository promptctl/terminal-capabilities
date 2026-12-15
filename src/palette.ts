import {context, display} from './decision.js'
import {copyScope, reason, sameScope, type Capture, type Reasons, type Scope} from './evidence.js'
import type {palette} from './operations.js'

// [LAW:domain-language] Keep the entry's own precision, index and recipient through cleanup.
export type PaletteEntry = Readonly<{scope: Scope; index: number; rgb: readonly [string, string, string]}>

function checkedIndex(index: number) {
  if (!Number.isInteger(index) || index < 0 || index > 255) throw new TypeError('Invalid palette index')
  return index
}

function copyEntry({scope, index, rgb}: PaletteEntry): PaletteEntry {
  const components = [rgb[0], rgb[1], rgb[2]] as const
  if (!Array.isArray(rgb) || rgb.length !== 3 || components.some(v => typeof v !== 'string' || !/^[\da-f]{1,4}$/i.test(v))) {
    throw new TypeError('Expected three hexadecimal palette components')
  }
  return Object.freeze({scope: copyScope(scope), index: checkedIndex(index), rgb: Object.freeze(components)})
}

function assessOperation(input: Capture, operation: typeof palette[number]) {
  const {facts, active, delivery, blocks} = context(input, operation)
  if (!display(input) || input.role === 'pager') blocks.push(reason('sink.noninteractive'))
  if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  if (active.some(item => item.kind === 'preference' && item.value === 'never' ||
      item.kind === 'state' && item.value === 'disabled')) blocks.push(reason('operation.disabled'))
  const grants = facts.before.filter(i => {
    const item = input.observations[i]!
    return item.kind === 'permission' && item.value === 'allow'
  })
  if (operation === 'palette.set' && !grants.length) blocks.push(reason('palette.grant-required'))
  const evidence: Reasons<string> = grants.length
    ? Object.freeze([...facts.reasons, reason('permission.allowed', grants)] as const) : facts.reasons
  const reasons: Reasons<string> = blocks.length
    ? Object.freeze([blocks[0]!, ...blocks.slice(1), ...evidence] as const) : evidence
  return Object.freeze({...facts, delivery, reasons, usable: !blocks.length && facts.support === 'supported'})
}

// [LAW:effects-at-boundaries] E55 shows that reset can discard a custom entry. The caller owns finally.
export function planPalette(input: Capture, index: number, original?: PaletteEntry) {
  checkedIndex(index)
  const saved = original === undefined ? undefined : copyEntry(original)
  const query = assessOperation(input, 'palette.query')
  const set = assessOperation(input, 'palette.set')
  const reset = assessOperation(input, 'palette.reset')
  const push = assessOperation(input, 'palette.push')
  const pop = assessOperation(input, 'palette.pop')
  const skip = (cause: string) => Object.freeze({kind: 'skip', cause} as const)
  function choose() {
    if (!set.usable) return skip(set.reasons[0].rule)
    if (saved && input.scope && sameScope(input.scope, saved.scope) && index === saved.index) {
      return Object.freeze({kind: 'restore', original: saved} as const)
    }
    if (push.usable && pop.usable) return Object.freeze({kind: 'stack'} as const)
    return skip(saved ? 'palette.original-mismatch' : 'palette.no-rollback')
  }
  return Object.freeze({index, query, set, reset, push, pop, action: choose()})
}
