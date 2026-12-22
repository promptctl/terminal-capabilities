import type {Capture} from './evidence.js'
import type {Geometry} from './geometry.js'
import {control, detectScreen, reversible, type ScreenControl, type ScreenState} from './screen.js'

export type Margins = Readonly<{top: number; bottom: number}>
export type RegionState = ScreenState & Readonly<{
  margins?: Margins
  origin?: 'screen' | 'region'
  autoWrap?: boolean
  pendingWrap?: boolean
}>
export type ScrollRequest = Margins & Readonly<{direction: 'up' | 'down'}>

function decline(status: 'unknown' | 'unsupported' | 'unavailable', reason: string) {
  return Object.freeze({kind: 'decline', status, reason} as const)
}

function refusal(item: ScreenControl) {
  if (item.evidence.support === 'unsupported') return decline('unsupported', item.reason)
  if (item.evidence.support === 'conflict' || item.evidence.delivery.outcome === 'unknown') return decline('unknown', item.reason)
  return decline(item.evidence.blocked ? 'unavailable' : 'unknown', item.reason)
}

function paired(pair: ReturnType<typeof reversible>) {
  if (!pair.request.usable) return refusal(pair.request)
  if (pair.initial !== 'disabled') return decline(pair.initial === 'enabled' ? 'unavailable' : 'unknown', pair.reason)
  if (!pair.restore.usable) return refusal(pair.restore)
  return undefined
}

// [LAW:domain-language] E51. A cursor report does not identify origin or the pending-wrap latch.
export function detectRegion(input: Capture, grid: Geometry, state: RegionState, request: ScrollRequest) {
  const {rows, recipient} = grid
  const {top, bottom, direction} = request
  if (!Number.isSafeInteger(top) || !Number.isSafeInteger(bottom) || top < 1 || top >= bottom ||
      (direction !== 'up' && direction !== 'down')) throw new RangeError('Expected one-based scroll bounds and direction')
  const {origin, margins: current, autoWrap, pendingWrap} = state
  const {absolute, save, alternate} = detectScreen(input, state)
  const margins = reversible(input, 'margins.set', 'csr', 'margins.reset', 'csr',
    current && rows ? current.top !== 1 || current.bottom !== rows : undefined)
  const wrap = reversible(input, 'wrap.disable', 'rmam', 'wrap.enable', 'smam',
    typeof autoWrap === 'boolean' ? !autoWrap : undefined)
  // [LAW:verifiable-goals] E143 and E144 move identical rows, but indexing adds a history row in the pane.
  const index = control(input, 'scroll.index', ['ind', 'indn'])
  const up = control(input, 'scroll.up', ['dl1', 'dl'])
  const down = control(input, 'scroll.down', ['ri', 'rin'])
  const scroll = direction === 'up' ? up : down
  function choose() {
    const rejected = [absolute, scroll, margins.request, margins.restore, save.request, save.restore]
      .find(control => control.evidence.support === 'unsupported')
    if (rejected) return refusal(rejected)
    if (!rows) return decline('unknown', 'grid.missing')
    if (recipient && [input.scope?.recipient, input.receiver?.handle].some(id => id && id !== recipient)) {
      return decline('unavailable', 'recipient.changed')
    }
    if (bottom > rows || (top === 1 && bottom === rows)) return decline('unavailable', 'region.bounds')
    if (!absolute.usable) return refusal(absolute)
    if (!scroll.usable) return refusal(scroll)
    if (!scroll.selected) return decline('unknown', 'scroll.encoding')
    const blocked = paired(margins) ?? paired(save)
    if (blocked) return blocked
    if (alternate.initial === 'unknown' || alternate.initial === 'conflict') {
      return decline('unknown', 'screen.' + alternate.initial)
    }
    if (origin !== 'screen' && origin !== 'region') return decline('unknown', 'origin.unknown')
    if (wrap.initial === 'unknown' || wrap.initial === 'conflict') return decline('unknown', 'wrap.' + wrap.initial)
    if (pendingWrap !== false) return decline(pendingWrap === true ? 'unavailable' : 'unknown', 'wrap.pending')
    const offset = origin === 'region' ? top - 1 : 0
    // [LAW:effects-at-boundaries] Only acquire the region after saving. Reset margins before restoring position.
    return Object.freeze({kind: 'confine', top, bottom, direction, row: top - offset,
      offset, reset: Object.freeze({top: 1, bottom: rows})} as const)
  }
  return Object.freeze({absolute, save, margins, origin, index, up, down, wrap, autoWrap, pendingWrap, action: choose()})
}

export type RegionPlan = ReturnType<typeof detectRegion>
