import type {Snapshot} from './snapshot.js'
import type {SessionSnapshot} from './session.js'
import type {LiveLayout} from './layout.js'
import type {Emphasis} from './operations.js'
import {planAttributes, planSpan} from './span.js'
import {detectScreen} from './screen.js'
import {detectRegion, type RegionState, type ScrollRequest} from './region.js'
import {readTheme, type ThemeSurface} from './theme.js'
import {planText} from './text.js'
import {rankCaptured} from './writers.js'

export type FrameWriter = Readonly<{
  sink?: string
  view: Snapshot | SessionSnapshot
  layout?: LiveLayout
  state?: RegionState
  surface?: ThemeSurface
}>
export type FrameRequest = Readonly<{
  mode?: 'append' | 'full' | ScrollRequest
  label: string
  url?: string
  symbol?: {readonly text: string; readonly ascii: string}
  attributes?: readonly Emphasis[]
  active?: readonly Emphasis[]
  span?: Readonly<{ownsStyle?: boolean; startsAtDefault?: boolean}>
}>

// [LAW:single-enforcer] Rank all sinks, including the machine report, before consulting any layout.
export function planFrame(writers: readonly FrameWriter[], request: FrameRequest) {
  const entries = Array.from({length: writers.length}, (_, i) => {
    const source = writers[i]!
    const {sink, view} = source
    const inactive = 'status' in view && view.status !== 'attached'
    return {source, sink, view, input: view.input, inactive}
  })
  const {checks, winner} = rankCaptured(entries)
  const decline = () => Object.freeze({kind: 'decline', checks} as const)
  if (!winner) return decline()
  const {source, view, input} = winner.entry
  const {layout: live, state = {}, surface} = source
  const {label, symbol, url, mode = 'append', attributes = [], active} = request
  const layout = live?.current
  const grid = layout?.geometry
  const identities = [input.receiver?.handle, input.scope?.recipient, grid?.recipient, layout?.width?.id]
    .filter(id => id !== undefined)
  const matched = new Set(identities).size <= 1
  const current = () => !layout || live!.isCurrent(layout)
  if (!current()) return decline()

  const theme = surface && 'status' in view ? readTheme(view, surface)
    : Object.freeze({variant: 'neutral', reason: 'unknown'} as const)
  // [LAW:no-ambient-temporal-coupling] A new placement cannot inherit the previous label's click receipt.
  const {ownsStyle = false, startsAtDefault = false} = request.span ?? {}
  const span = planSpan(view, {ownsStyle: !active?.length && ownsStyle, startsAtDefault})
  const marks = planAttributes(view, attributes, active ?? (span.kind === 'write' && span.begin ? [] : undefined))
  if (span.kind !== 'write' || marks.kind !== 'write') return decline()
  const glyph = symbol && (matched && layout?.planText ? layout.planText(symbol.text, symbol, input)
    : planText(input, symbol.text, symbol))
  if (glyph?.action.kind === 'reroute') return decline()
  const prefix = glyph ? glyph.action.text + ' ' : ''
  const address = url ? ' ' + url : ''
  // [LAW:domain-language] The visible URL and actual substitute occupy cells too.
  const text = prefix + label + address
  const width = matched ? layout?.width?.measure(text) : undefined
  const screen = detectScreen(input, state)
  const region = typeof mode === 'object' && grid && matched ? detectRegion(input, grid, state, mode) : undefined
  function redraw() {
    const append = (reason: string) => Object.freeze({kind: 'append', reason} as const)
    if (mode === 'append') return append('requested')
    if (!matched) return append('recipient.changed')
    const motion = view.check('motion').action
    if (motion.kind !== 'use') return append(motion.cause)
    if (!width || width.action !== 'fit') return append('width.' + (width?.action ?? 'unknown'))
    if (mode === 'full') {
      if (!screen.alternate.usable) return append(screen.alternate.reason)
      if (!screen.absolute.usable) return append(screen.absolute.reason)
      if (!screen.display.usable) return append(screen.display.reason)
      if (state.origin !== 'screen' || state.pendingWrap !== false ||
          state.margins?.top !== 1 || state.margins.bottom !== grid?.rows) return append('screen.state')
      // [LAW:no-ambient-temporal-coupling] E142. The switch already owns the position save.
      return Object.freeze({kind: 'full'} as const)
    }
    if (!region) return append('grid.missing')
    const {action} = region
    if (action.kind === 'decline') return append(action.reason)
    if (!screen.line.usable) return append(screen.line.reason)
    const paint = (action.direction === 'up' ? action.bottom : action.top) - action.offset
    return Object.freeze({kind: 'partial', scroll: action, paint} as const)
  }
  const action = redraw()
  if (!current()) return decline()
  // [LAW:single-enforcer] Later mode decisions must follow the same selected attachment.
  const selected = (candidate: SessionSnapshot) => candidate.input === input &&
    'generation' in view && candidate.generation === view.generation && candidate.status === 'attached'
  return Object.freeze({kind: 'write', index: winner.index, sink: winner.entry.sink, selected,
    checks, action, current, theme,
    prefix, label, address, url, text, glyph, width, screen, region, span, marks} as const)
}

export type FramePlan = ReturnType<typeof planFrame>
