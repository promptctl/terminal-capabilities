import {catalogue} from './catalogue.js'
import {context, display, type textDecision} from './decision.js'
import {reason, type Capture, type Reasons, type Support} from './evidence.js'
import type {Build} from './versions.js'

type Fallback = Readonly<{kind: 'fallback'; text: 'plain-url' | 'reroute'; cause: string}>
type Use = Readonly<{
  kind: 'use'
  encoding: 'osc8'
  forced?: true
  route: readonly Readonly<{kind: 'native' | 'unknown'; at: number}>[]
  text: 'include-url' | 'linked-label'
}>
// [LAW:types-are-the-program] A negative or conflicting answer carries no usable route.
export type LinkAdvice = Readonly<{
  operation: 'hyperlink'
  reasons: Reasons<string>
  preference: 'always' | 'never' | 'auto'
} & (
  | {support: 'supported'; action: Use | Fallback}
  | {support: 'unknown'; action: (Use & {forced: true}) | Fallback}
  | {support: 'conflict' | 'unsupported'; action: Fallback}
)>

// [LAW:effects-at-boundaries] A caller declaration supersedes inherited process hints.
function identity(input: Capture): Build | undefined {
  if (input.build) return input.build
  const {TERM_PROGRAM: name, TERM_PROGRAM_VERSION: version} = input.env
  if (name?.toLowerCase() === 'alacritty') {
    return version ? {product: 'alacritty', version} : {product: 'alacritty'}
  }
  return undefined
}

export function linkDecision(input: Capture, rules: ReturnType<typeof catalogue>,
  text: ReturnType<typeof textDecision>) {
  const plain = text.advice
  const {facts, active, blocks, delivery} = context(input, 'hyperlink')
  const build = identity(input)
  const parser = build && rules.lookup(build, 'osc8.parser')
  const support: Support = facts.support === 'unknown' ? parser?.inferred ?? 'unknown' : facts.support
  const preferences = active.filter(x => x.kind === 'preference')
  // [LAW:single-enforcer] Explicit intent can cross uncertainty, never denial or a shared sink.
  const preference = input.links ?? (preferences.some(p => p.value === 'never') ? 'never'
    : preferences.some(p => p.value === 'always') ? 'always' : 'auto')
  const forced = preference === 'always'
  if (preference === 'never') blocks.push(reason('links.disabled'))
  if (support === 'unsupported' || support === 'conflict') blocks.push(reason('links.' + support))
  if (input.activation === 'unsafe') blocks.push(reason('activation.unsafe'))
  if (!forced) {
    if (!display(input)) blocks.push(reason('sink.redirected'))
    if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
    if (support === 'unknown') blocks.push(reason('links.unknown'))
  }
  // [LAW:composability] Even OSC 8 requires a printable label.
  if (plain.action.kind === 'reroute' && !blocks.length) blocks.push(plain.reasons[0])
  const lead = blocks[0] ?? reason(forced ? 'links.forced' : 'links.available')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), ...facts.reasons,
    ...(parser ? [reason(input.build ? 'identity.declared' : 'identity.environment-hint'),
      reason('parser.' + parser.inferred)] : []),
    ...(forced && delivery.outcome === 'unknown' ? [reason('path.unknown')] : []),
    ...(input.activation === 'unsafe' ? [] : [reason('activation.' + input.activation)])] as const)
  const base = {operation: 'hyperlink', preference, reasons} as const
  function decide(): LinkAdvice {
    if (blocks.length || support === 'unsupported' || support === 'conflict') {
      return {...base, support, action: Object.freeze({kind: 'fallback', cause: lead.rule,
        text: plain.action.kind === 'reroute' ? 'reroute' : 'plain-url'} as const)}
    }
    const route = Object.freeze(delivery.steps.map(({kind, at}) =>
      Object.freeze({kind: kind === 'native' ? 'native' : 'unknown', at} as const)))
    const action: Use = Object.freeze({kind: 'use', encoding: 'osc8', route,
      text: input.activation === 'exact' && delivery.outcome === 'delivered' ? 'linked-label' : 'include-url'})
    if (support === 'unknown' || forced) return {...base, support, action: Object.freeze({...action, forced: true})}
    return {...base, support, action}
  }
  return {advice: Object.freeze(decide()), parser, facts, delivery, related: [text]}
}
