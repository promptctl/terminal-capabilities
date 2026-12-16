import {context, display, type textDecision} from './decision.js'
import {reason, type Capture, type Reasons, type Support} from './evidence.js'
import type {Depth} from './preferences.js'
import {terminfoDepth} from './terminfo.js'

// [LAW:single-enforcer] Colour and motion share the explicit false-like exceptions in the E05 comparison.
function continuousIntegration(input: Capture) {
  const value = input.env.CI
  return !!value && value !== 'false' && value !== '0'
}

// [LAW:domain-language] Infer a presentation profile, never the pixels or contrast of a span (F41).
function profile(input: Capture): Depth | 'none' | 'unknown' {
  if (input.depth !== undefined) return input.depth
  const {TERM, COLORTERM} = input.env
  if (TERM === 'dumb' || (!display(input) && input.role !== 'pager')) return 'unknown'
  if (COLORTERM === 'truecolor' || COLORTERM === '24bit' || TERM?.endsWith('-direct')) return 'rgb'
  const supplied = input.terminfo && terminfoDepth(input.terminfo, TERM)
  if (supplied) return supplied
  if (TERM?.endsWith('-256color')) return 'indexed'
  if (input.role === 'pager' || /^(ansi|xterm|screen|tmux|linux|vt100)(-|$)/.test(TERM ?? '')) return 'basic'
  return 'unknown'
}

// [LAW:domain-language] F58. Support here means the requested fidelity survives this path.
const depths: readonly Depth[] = ['rgb', 'indexed', 'basic']
function fidelity(input: Capture, depth: Depth) {
  const {facts, delivery, blocks, active} = context(input, `colour.${depth}`)
  if (active.some(item => (item.kind === 'preference' && item.value === 'never') ||
    (item.kind === 'state' && item.value === 'disabled'))) blocks.push(reason('operation.disabled'))
  const blocked = blocks.length > 0 || facts.support === 'unsupported' || facts.support === 'conflict'
  return Object.freeze({depth, support: facts.support, delivery, blocked,
    reasons: Object.freeze([...blocks, ...facts.reasons])})
}

export function colourDecision(input: Capture, text: ReturnType<typeof textDecision>['advice']) {
  const {facts, blocks, delivery} = context(input, 'colour')
  const {requested, source, malformed, suppressed} = input.colour
  const inferred = profile(input)
  const encodings = Object.freeze(depths.map(depth => fidelity(input, depth)))
  // [LAW:single-enforcer] A hint can guide the first choice. Require positive evidence to substitute another encoding.
  const confirmed = encodings.find(e => !e.blocked && e.support === 'supported')
  const explicit = requested === 'basic' || requested === 'indexed' || requested === 'rgb'
  const preferred = explicit ? requested : confirmed?.depth ??
    (inferred === 'unknown' || inferred === 'none' ? 'basic' : inferred)
  const choice = encodings.slice(depths.indexOf(preferred)).find(e =>
    !e.blocked && (e.depth === preferred || e.support === 'supported'))
  const support: Support = facts.support !== 'unknown' ? facts.support
    : inferred === 'none' ? 'unsupported' : inferred === 'unknown' && !confirmed ? 'unknown' : 'supported'
  const forced = requested !== 'never' && requested !== 'auto'
  if (support === 'conflict' || support === 'unsupported' || inferred === 'none') blocks.push(reason('colour.unavailable'))
  if (!choice) blocks.push(reason('colour.no-encoding'))
  if (requested === 'never') blocks.push(reason('colour.disabled'))
  if (requested === 'auto') {
    if (!display(input) && input.role !== 'pager') blocks.push(reason('sink.redirected'))
    if (continuousIntegration(input)) blocks.push(reason('sink.ci'))
    if (support === 'unknown') blocks.push(reason('colour.unknown'))
  }
  const lead = blocks[0] ?? reason(forced ? 'colour.forced' : input.role === 'pager' ? 'colour.pager' : 'colour.auto')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), reason('intent.' + source),
    ...(malformed ? [reason('intent.malformed-force')] : []),
    ...(input.colour.unrecognisedCli ? [reason('intent.malformed-clicolor')] : []),
    ...suppressed.map(s => reason('suppressed.' + s)),
    ...facts.reasons] as const)
  const action = blocks.length || !choice
    ? Object.freeze({kind: 'fallback', text: text.action.kind === 'write' ? 'plain' : 'reroute', cause: lead.rule} as const)
    : Object.freeze({kind: 'use', encoding: choice.depth, forced} as const)
  return {facts, delivery, advice: Object.freeze({operation: 'colour' as const, support, inferred, requested, source, encodings, reasons, action})}
}

type Independent = 'motion' | 'input.raw' | 'glyph'

// [LAW:single-enforcer] Each permission, preference and support claim belongs to just one operation.
export function independent<K extends Independent>(input: Capture, operation: K) {
  const {facts, active, blocks, delivery} = context(input, operation)
  const allow = active.some(item => item.kind === 'permission' && item.value === 'allow')
  const off = active.some(item => item.kind === 'preference' && item.value === 'never')
  // [LAW:domain-language] Locale suggests a usable encoding. Only a scoped observation speaks for glyph coverage.
  const support = facts.support
  if (support === 'unsupported' || support === 'conflict') blocks.push(reason('operation.' + support))
  if (off) blocks.push(reason('operation.disabled'))
  if (operation === 'glyph') {
    const locale = input.env.LC_ALL || input.env.LC_CTYPE || input.env.LANG
    const utf8 = /(?:^|[.])utf-?8(?:@.*)?$/i.test(locale ?? '')
    if (input.glyph === 'ascii') blocks.push(reason('glyph.ascii'))
    if (input.glyph === 'auto' && !utf8 && support === 'unknown') blocks.push(reason('glyph.unknown'))
  } else {
    if (!display(input) || input.role === 'pager') blocks.push(reason('sink.noninteractive'))
    if (delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
    if (operation === 'input.raw') {
      if (!allow || support !== 'supported') blocks.push(reason('input.grant-required'))
    } else {
      if (input.motion === 'never') blocks.push(reason('motion.disabled'))
      if (input.motion === 'auto' && (continuousIntegration(input) || input.env.TERM === 'dumb' || support !== 'supported')) {
        blocks.push(reason('motion.unconfirmed'))
      }
    }
  }
  const tentative = operation === 'glyph' && support === 'unknown'
  const lead = blocks[0] ?? reason(tentative
    ? input.glyph === 'unicode' ? 'glyph.requested' : 'glyph.utf8-locale'
    : operation + '.available')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), ...facts.reasons] as const)
  const fallback = operation === 'glyph' ? 'ascii' : operation === 'motion' ? 'static' : 'cooked'
  const action = blocks.length ? Object.freeze({kind: 'fallback', text: fallback, cause: lead.rule} as const)
    : operation === 'glyph'
      ? Object.freeze({kind: 'use', encoding: 'unicode', fallback: 'ascii'} as const)
      : Object.freeze({kind: 'use', encoding: operation} as const)
  return {facts, delivery, advice: Object.freeze({operation, support, reasons, action})}
}
