import type {Snapshot} from './snapshot.js'

// [LAW:effects-at-boundaries] Only the owner can decide whether resetting surrounding SGR is permissible.
export function planSpan(view: Snapshot, {ownsStyle = false, startsAtDefault = false}:
  {ownsStyle?: boolean; startsAtDefault?: boolean} = {}) {
  const text = view.check('text').action
  if (text.kind === 'reroute') return text
  const link = view.check('hyperlink').action
  const colour = view.check('colour').action
  const full = ownsStyle === true && view.check('style.reset').action.kind === 'use'
  const hide = ownsStyle === true && startsAtDefault === true && view.check('underline.reset').action.kind === 'use'
  const foreground = full && colour.kind === 'use' ? colour.encoding : undefined

  // [LAW:domain-language] F97. When the widget supplies the same dashed shape, use the simpler encoding.
  const dashed = link.kind === 'use' && link.linkedUnderline === 'dashed'
  const ranked = dashed ? ['underline.single', 'underline.curly', 'underline.double'] as const
    : ['underline.curly', 'underline.double', 'underline.single'] as const
  const underline = full || hide ? ranked.find(op => view.check(op).action.kind === 'use') : undefined
  const tint = !!underline && full && view.check('underline.colour').action.kind === 'use'
  // [LAW:no-ambient-temporal-coupling] F96. A prior 24 can leave tint hidden until the next line.
  const begin = full ? 'style.reset' as const : undefined
  const reset = begin ?? (underline ? 'underline.reset' : undefined)
  return Object.freeze({kind: 'write', link, foreground, underline, tint, begin, reset} as const)
}
