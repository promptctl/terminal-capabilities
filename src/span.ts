import type {Snapshot} from './snapshot.js'

// [LAW:effects-at-boundaries] Only the owner can decide whether resetting surrounding SGR is permissible.
export function planSpan(view: Snapshot, {ownsStyle = false}: {ownsStyle?: boolean} = {}) {
  const text = view.check('text').action
  if (text.kind === 'reroute') return text
  const link = view.check('hyperlink').action
  const colour = view.check('colour').action
  const full = ownsStyle === true && view.check('style.reset').action.kind === 'use'
  const hide = ownsStyle === true && view.check('underline.reset').action.kind === 'use'
  const foreground = full && colour.kind === 'use' ? colour.encoding : undefined

  // [LAW:domain-language] F97. When the widget supplies the same dashed shape, use the simpler encoding.
  const dashed = link.kind === 'use' && link.linkedUnderline === 'dashed'
  const single = view.check('underline.single').action
  const preferred = dashed && single.kind === 'use' ? single : view.check('underline.curly').action
  const encoding = preferred.kind === 'use' ? preferred.encoding
    : preferred.text === 'underline.single' ? preferred.text : undefined
  const underline = full || hide ? encoding : undefined
  // [LAW:single-enforcer] Hiding the shape cannot erase latent tint. Keep a usable line even without colour.
  const tint = !!underline && full && view.check('underline.colour').action.kind === 'use'
  const reset = foreground || tint ? 'style.reset' : underline ? hide ? 'underline.reset' : 'style.reset' : undefined
  return Object.freeze({kind: 'write', link, foreground, underline, tint, reset} as const)
}
