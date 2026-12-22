import {assessActivation, type ActivationEvidence} from './activation.js'
import {resetOf, type Emphasis, type SelectiveReset} from './operations.js'
import type {Snapshot} from './snapshot.js'

// [LAW:effects-at-boundaries] Only the owner can decide whether resetting surrounding SGR is permissible.
export function planSpan(view: Snapshot, {ownsStyle = false, startsAtDefault = false, activation}:
  {ownsStyle?: boolean; startsAtDefault?: boolean; activation?: ActivationEvidence} = {}) {
  const text = view.check('text').action
  if (text.kind === 'reroute') return text
  const assessment = activation && assessActivation(view, activation)
  const link = spanLink(view, assessment)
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
  return Object.freeze({kind: 'write', link, activation: assessment, foreground, underline, tint, begin, reset} as const)
}

// [LAW:single-enforcer] Per-span evidence can narrow the link action. It cannot bypass delivery or policy.
function spanLink(view: Snapshot, activation?: ReturnType<typeof assessActivation>) {
  const action = view.check('hyperlink').action
  if (action.kind !== 'use') return action
  if (activation?.status === 'unsafe') {
    return Object.freeze({kind: 'fallback', text: 'plain-url', cause: activation.reason} as const)
  }
  // [LAW:domain-language] A provider over plain text cannot prove what a new OSC link would activate.
  const confirmed = activation?.status === 'exact' && activation.encoding === 'osc8' && view.explain('hyperlink').delivery.outcome === 'delivered'
  return Object.freeze({...action, text: confirmed ? 'linked-label' : 'include-url'} as const)
}

// [LAW:effects-at-boundaries] The caller supplies the enclosing attributes. No SGR 0 or ownership of a link.
export function planAttributes(view: Snapshot, requested: readonly Emphasis[], active?: readonly Emphasis[]) {
  const text = view.check('text').action
  if (text.kind === 'reroute') return text
  const open: Emphasis[] = []
  const close = new Set<SelectiveReset>()
  const restore = new Set<Emphasis>()
  const outer = new Set(active)
  const omitted: Readonly<{attribute: Emphasis; reason: string}>[] = []
  for (const attribute of new Set(requested)) {
    if (!Object.hasOwn(resetOf, attribute)) throw new TypeError('Expected a text attribute')
    if (outer.has(attribute)) continue
    const reset = resetOf[attribute]
    const mark = view.check(attribute)
    const stop = view.check(reset)
    // [LAW:domain-language] E147. Intensity reset also clears an enclosing intensity.
    const resume = [...outer].find(item => resetOf[item] === reset)
    const reason = !active ? 'outer.unknown'
      : mark.action.kind !== 'use' ? mark.reasons[0].rule
      : stop.action.kind !== 'use' ? reset + '.unavailable'
      : resume && view.check(resume).action.kind !== 'use' ? 'outer.unrestorable' : undefined
    if (reason) omitted.push(Object.freeze({attribute, reason}))
    else {
      open.push(attribute)
      close.add(reset)
      if (resume) restore.add(resume)
    }
  }
  return Object.freeze({kind: 'write', open: Object.freeze(open),
    close: Object.freeze([...[...close].reverse(), ...restore]),
    omitted: Object.freeze(omitted)} as const)
}

export type AttributePlan = ReturnType<typeof planAttributes>
