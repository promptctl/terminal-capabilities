import {catalogue} from './catalogue.js'
import {context, display, type textDecision} from './decision.js'
import {reason, type DiagnosticFacts, type Reasons, type Support} from './evidence.js'
import {alacritty} from './facts.js'
import type {Build} from './versions.js'

type Fallback = Readonly<{kind: 'fallback'; text: 'plain-url' | 'reroute'; cause: string}>
type Use = Readonly<{
  kind: 'use'
  encoding: 'osc8'
  linkedUnderline?: 'dashed'
  forced?: true
  route: readonly Readonly<{kind: 'native' | 'wrapped' | 'unknown'; at: number}>[]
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

export type DisplayIdentity = Readonly<{
  source: 'probe' | 'declared' | 'injected'
  at: number
  identity: string
}>

// [LAW:parse-dont-validate] E28b/e contain executable output. Only E23 supplies a wire spelling.
function identify({source, identity}: DisplayIdentity): Build | undefined {
  const vte = /^VTE\((\d+)\)$/.exec(identity)
  if (vte) return {product: 'vte', version: vte[1]!}
  if (source === 'declared') {
    for (const [version, revision] of alacritty) {
      if (identity === 'alacritty ' + version + ' (' + revision + ')') return {product: 'alacritty', version}
    }
  }
  return undefined
}

// [LAW:one-source-of-truth] An unmatched display identity also displaces a weaker environment hint.
export function linkIdentity(input: DiagnosticFacts, display?: DisplayIdentity) {
  if (input.build) return {build: input.build, source: 'declared'} as const
  if (display) return {build: identify(display), source: display.source, at: display.at} as const
  // [LAW:domain-language] A remote process environment cannot identify the receiving widget.
  if (input.receiver) return
  const {TERM_PROGRAM: name, TERM_PROGRAM_VERSION: version} = input.env
  if (name?.toLowerCase() === 'alacritty') {
    const build: Build = version ? {product: 'alacritty', version} : {product: 'alacritty'}
    return {build, source: 'environment-hint'} as const
  }
  return undefined
}

// [LAW:one-source-of-truth] A broadcast already has the effective endpoint, including any attributed reply.
export function linkPolicy(input: DiagnosticFacts, rules: ReturnType<typeof catalogue>, endpoint: Support) {
  const {facts, active, blocks, delivery, checkEnabled, pathBlock} = context(input, 'hyperlink', undefined, rules)
  const support: Support = facts.support === 'unknown' ? endpoint : facts.support
  const preferences = active.filter(x => x.kind === 'preference')
  // [LAW:single-enforcer] Explicit intent can cross uncertainty, never denial or a shared sink.
  const preference = input.links ?? (preferences.some(p => p.value === 'never') ? 'never'
    : preferences.some(p => p.value === 'always') ? 'always' : 'auto')
  const forced = preference === 'always'
  if (preference === 'never') blocks.push(reason('links.disabled'))
  if (support === 'unsupported' || support === 'conflict') blocks.push(reason('links.' + support))
  // [LAW:domain-language] A disabled widget still has its parser, even under explicit link preference.
  checkEnabled('state')
  if (input.activation === 'unsafe') blocks.push(reason('activation.unsafe'))
  if (!forced && !display(input)) blocks.push(reason('sink.redirected'))
  // [LAW:single-enforcer] A shared encoder may supply its own path and endpoint, never override a refusal.
  const restriction = blocks.find(item => item !== pathBlock)?.rule
  return {support, facts, preference, blocks, delivery, restriction, forced}
}

export function linkDecision(input: DiagnosticFacts, rules: ReturnType<typeof catalogue>,
  text: ReturnType<typeof textDecision>, observed?: DisplayIdentity) {
  const plain = text.advice
  const selected = linkIdentity(input, observed)
  const parser = selected?.build && {...rules.lookup(selected.build, 'osc8.parser'),
    source: selected.source, ...('at' in selected && {at: selected.at})}
  const {facts, blocks, preference, support, delivery, forced} = linkPolicy(input, rules, parser?.inferred ?? 'unknown')
  // [LAW:composability] A preference cannot construct a missing envelope or establish its size.
  const unresolved = delivery.steps.find(step => step.needs)?.needs
  if (unresolved) blocks.push(reason('path.' + unresolved))
  if (!forced) {
    if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
    if (support === 'unknown') blocks.push(reason('links.unknown'))
  }
  // [LAW:composability] Even OSC 8 requires a printable label.
  if (plain.action.kind === 'reroute' && !blocks.length) blocks.push(plain.reasons[0])
  const lead = blocks[0] ?? reason(forced ? 'links.forced' : 'links.available')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), ...facts.reasons,
    ...(selected ? [reason('identity.' + selected.source),
      reason(parser ? 'parser.' + parser.inferred : 'identity.unrecognized')] : []),
    ...(forced && delivery.outcome === 'unknown' ? [reason('path.unknown')] : []),
    ...(input.activation === 'unsafe' ? [] : [reason('activation.' + input.activation)])] as const)
  const base = {operation: 'hyperlink', preference, reasons} as const
  function decide(): LinkAdvice {
    if (blocks.length || support === 'unsupported' || support === 'conflict') {
      return {...base, support, action: Object.freeze({kind: 'fallback', cause: lead.rule,
        text: plain.action.kind === 'reroute' ? 'reroute' : 'plain-url'} as const)}
    }
    const route = Object.freeze(delivery.steps.map(({kind, at}) =>
      Object.freeze({kind: kind === 'native' || kind === 'wrapped' ? kind : 'unknown', at} as const)))
    // [LAW:domain-language] Only a delivered link can combine with a line on this display.
    const dashed = delivery.outcome === 'delivered' && selected?.build &&
      rules.lookup(selected.build, 'osc8.dashed').inferred === 'supported'
    const action: Use = Object.freeze({kind: 'use', encoding: 'osc8', route,
      ...(dashed && {linkedUnderline: 'dashed' as const}),
      text: input.activation === 'exact' && delivery.outcome === 'delivered' ? 'linked-label' : 'include-url'})
    if (support === 'unknown' || forced) return {...base, support, action: Object.freeze({...action, forced: true})}
    return {...base, support, action}
  }
  return {advice: Object.freeze(decide()), parser, facts, delivery, related: [text]}
}
