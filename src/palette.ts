import {effect} from './decision.js'
import {copyScope, sameScope, type Capture, type Scope} from './evidence.js'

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

// [LAW:effects-at-boundaries] E55 shows that reset can discard a custom entry. The caller owns finally.
export function planPalette(input: Capture, index: number, original?: PaletteEntry) {
  checkedIndex(index)
  const saved = original === undefined ? undefined : copyEntry(original)
  const query = effect(input, 'palette.query')
  const set = effect(input, 'palette.set', {grant: 'palette.grant-required'})
  const reset = effect(input, 'palette.reset')
  const push = effect(input, 'palette.push')
  const pop = effect(input, 'palette.pop')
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
