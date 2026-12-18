import type {catalogue} from './catalogue.js'
import {context, display, type textDecision} from './decision.js'
import {hostDepths as bits, reason, type Capture, type DiagnosticFacts, type Reasons, type Support} from './evidence.js'
import type {Depth} from './preferences.js'
import {terminfoDepth} from './terminfo.js'

// [LAW:single-enforcer] Colour and motion share the explicit false-like exceptions in the E05 comparison.
function continuousIntegration(input: DiagnosticFacts) {
  const value = input.env.CI
  return !!value && value !== 'false' && value !== '0'
}

// [LAW:one-source-of-truth] One ordering for comparing reports and selecting a usable encoding.
const depths: readonly Depth[] = ['rgb', 'indexed', 'basic']
type Level = Depth | 'none' | 'unknown'

function hint(input: DiagnosticFacts, pager: boolean): {level: Level; source: string} {
  const {TERM, COLORTERM} = input.env
  if (TERM === 'dumb' || (!display(input) && !pager)) return {level: 'unknown', source: 'unavailable'}
  const supplied = input.terminfo && terminfoDepth(input.terminfo, TERM)
  if (supplied?.level === 'rgb') return supplied
  if (COLORTERM === 'truecolor' || COLORTERM === '24bit') return {level: 'rgb', source: 'COLORTERM'}
  if (TERM?.endsWith('-direct')) return {level: 'rgb', source: 'TERM'}
  if (supplied) return supplied
  if (TERM?.endsWith('-256color')) return {level: 'indexed', source: 'TERM'}
  if (/^(ansi|xterm|screen|tmux|linux|vt100)(-|$)/.test(TERM ?? '')) return {level: 'basic', source: 'TERM'}
  if (pager) return {level: 'basic', source: 'pager'}
  return {level: 'unknown', source: 'unavailable'}
}

// [LAW:domain-language] E05. A policy-influenced host answer cannot establish unforced capability.
function profile(input: DiagnosticFacts, pager: boolean, before: readonly number[], assessed: readonly ReturnType<typeof fidelity>[]) {
  const local = hint(input, pager)
  const readings: number[] = [], effective: number[] = []
  let lowest: keyof typeof bits | undefined
  let disagreement = false
  for (const index of before) {
    const item = input.observations[index]!
    if (item.kind !== 'depth') continue
    if (item.basis === 'effective') {
      effective.push(index)
      continue
    }
    readings.push(index)
    if (lowest !== undefined && lowest !== item.value) disagreement = true
    if (lowest === undefined || lowest > item.value) lowest = item.value
  }
  const reported = lowest === undefined ? undefined : bits[lowest]
  // [LAW:one-source-of-truth] Preserve the source of the winning depth and the competing readings.
  const {level, source} = input.depth !== undefined ? {level: input.depth, source: 'declared'} :
    reported ? {level: reported, source: 'host'} : local
  const differs = (value: Level | undefined) => value !== undefined && value !== 'unknown' && value !== level
  const conflicts = assessed.flatMap(({facts, encoding}) => facts.before.filter(index => {
    const item = input.observations[index]!
    if (item.kind !== 'support' || level === 'unknown') return false
    return item.value ? level === 'none' || depths.indexOf(encoding.depth) < depths.indexOf(level)
      : encoding.depth === level
  }))
  const depth = Object.freeze({level, source, hint: Object.freeze(local), reported,
    disagreement: disagreement || differs(local.level) || differs(reported) || conflicts.length > 0,
    readings: Object.freeze(readings), effective: Object.freeze(effective)})
  return {depth, conflicts}
}

function fidelity(input: DiagnosticFacts, depth: Depth, staged: boolean, rules?: ReturnType<typeof catalogue>) {
  const {facts, delivery, blocks, checkEnabled, pathBlock} = context(input, `colour.${depth}`, undefined, rules)
  checkEnabled()
  if (staged && delivery.outcome === 'unknown') blocks.push(reason('path.unknown'))
  const blocked = blocks.length > 0 || facts.support === 'unsupported' || facts.support === 'conflict'
  const reasons = Object.freeze([...blocks, ...facts.reasons])
  // [LAW:single-enforcer] Only the converter's own transformation can be overcome by choosing its output.
  const converted = delivery.outcome === 'transformed' && delivery.steps.some(s => s.effect === 'rgb-to-indexed') &&
    blocks.every(block => block === pathBlock) && facts.support !== 'unsupported' && facts.support !== 'conflict'
  const measured = facts.support === 'supported' && (!blocked || converted)
  return {facts, measured, converted, encoding: Object.freeze({depth, support: facts.support, delivery, blocked, reasons})}
}

export function colourDecision(input: DiagnosticFacts, text: ReturnType<typeof textDecision>, rules?: ReturnType<typeof catalogue>) {
  const {facts, blocks, delivery, checkEnabled} = context(input, 'colour')
  checkEnabled()
  if (text.advice.action.kind === 'reroute' && !blocks.length) blocks.push(reason('text.unavailable'))
  const {requested, source, malformed, suppressed} = input.colour
  const hops = typeof input.path === 'object' && 'hops' in input.path ? input.path.hops : []
  const staged = hops.length > 0
  const {pager} = input
  const assessed = depths.map(depth => fidelity(input, depth, staged, rules))
  const encodings = Object.freeze(assessed.map(item => item.encoding))
  // [LAW:single-enforcer] Determine support before applying the requested upper bound.
  const confirmed = encodings.find(e => e.support === 'supported')
  const {depth, conflicts} = profile(input, pager, facts.before, assessed)
  const inferred = depth.level
  const unavailable = input.depth === 'none' || inferred === 'none' && !confirmed
  const explicit = requested === 'basic' || requested === 'indexed' || requested === 'rgb'
  const first = explicit ? depths.indexOf(requested) : 0
  // [LAW:single-enforcer] A measured encoding outranks a bit-depth estimate. A request sets an upper bound.
  const limit = input.depth ?? depth.reported
  const ceiling = limit && limit !== 'none' && limit !== 'unknown' ? depths.indexOf(limit) : 0
  // A measurement of one disabled encoding supplies no evidence for another.
  const estimate = inferred === 'unknown' && (!confirmed || facts.support === 'supported' || requested === 'minimum')
    ? 'basic' : inferred
  // [LAW:single-enforcer] F90. Rank the source before conversion, then require an intact indexed path.
  const measured = assessed.find(item => item.measured)
  const preferred = explicit ? depths[Math.max(first, ceiling)] : measured?.encoding.depth ?? estimate
  const conversion = assessed.find(item => item.converted)
  const translated = !!conversion && (conversion.measured || preferred === 'rgb' && inferred !== 'none')
  const eligible = (e: typeof encodings[number], index: number) =>
    !unavailable && index >= first && !e.blocked &&
    (e.support === 'supported' || inferred !== 'none' && e.depth === preferred || translated && e.depth === 'indexed')
  // [LAW:domain-language] A measured basic route can preserve a colour when a layer remaps palette indices.
  const choice = encodings.find(eligible) ?? encodings.find(e => e.depth === 'basic' && !e.blocked &&
    !unavailable && inferred !== 'unknown' && inferred !== 'none' &&
    e.delivery.steps.some(s => s.line?.support === 'supported'))
  const support: Support = facts.support !== 'unknown' ? facts.support
    : unavailable ? 'unsupported' : inferred === 'unknown' && !confirmed ? 'unknown' : 'supported'
  const forced = requested !== 'never' && requested !== 'auto'
  if (support === 'conflict' || support === 'unsupported' || unavailable) blocks.push(reason('colour.unavailable'))
  if (!choice) {
    if (staged && encodings.some((e, i) => i >= first && e.delivery.outcome === 'unknown')) blocks.push(reason('path.unknown'))
    blocks.push(reason('colour.no-encoding'))
  }
  if (requested === 'never') blocks.push(reason('colour.disabled'))
  if (requested === 'auto') {
    if (!display(input) && !pager) blocks.push(reason('sink.redirected'))
    if (continuousIntegration(input)) blocks.push(reason('sink.ci'))
    if (support === 'unknown') blocks.push(reason('colour.unknown'))
  }
  const lead = blocks[0] ?? reason(forced ? 'colour.forced' : pager ? 'colour.pager' : 'colour.auto')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), reason('intent.' + source),
    ...(malformed ? [reason('intent.malformed-force')] : []),
    ...(input.colour.unrecognisedCli ? [reason('intent.malformed-clicolor')] : []),
    ...suppressed.map(s => reason('suppressed.' + s)),
    reason('depth.' + depth.source, depth.source === 'host' ? depth.readings : []),
    ...(depth.disagreement ? [reason('depth.disagreement', [...depth.readings, ...conflicts])] : []),
    ...(depth.effective.length ? [reason('depth.effective', depth.effective)] : []),
    ...(translated && choice?.depth === 'indexed' ? [reason('colour.quantized')] : []),
    ...facts.reasons] as const)
  const action = blocks.length || !choice
    ? Object.freeze({kind: 'fallback', text: text.advice.action.kind === 'write' ? 'plain' : 'reroute', cause: lead.rule} as const)
    : Object.freeze({kind: 'use', encoding: choice.depth, forced} as const)
  const related = assessed.map(({facts, encoding}, i) => ({facts, reasons: encoding.reasons, usable: !blocks.length && (encoding === choice || eligible(encoding, i))}))
  related.push(text)
  return {facts, delivery, related, advice: Object.freeze({operation: 'colour' as const, support, inferred, depth, requested, source, encodings, reasons, action})}
}

type Independent = 'motion' | 'glyph'

// [LAW:single-enforcer] Each permission, preference and support claim belongs to just one operation.
export function independent<K extends Independent>(input: Capture, operation: K) {
  const {facts, active, blocks, delivery} = context(input, operation)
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
    if (input.motion === 'never') blocks.push(reason('motion.disabled'))
    if (input.motion === 'auto' && (continuousIntegration(input) || input.env.TERM === 'dumb' || support !== 'supported')) {
      blocks.push(reason('motion.unconfirmed'))
    }
  }
  const tentative = operation === 'glyph' && support === 'unknown'
  const lead = blocks[0] ?? reason(tentative
    ? input.glyph === 'unicode' ? 'glyph.requested' : 'glyph.utf8-locale'
    : operation + '.available')
  const reasons: Reasons<string> = Object.freeze([lead, ...blocks.slice(1), ...facts.reasons] as const)
  const fallback = operation === 'glyph' ? 'ascii' : 'static'
  const action = blocks.length ? Object.freeze({kind: 'fallback', text: fallback, cause: lead.rule} as const)
    : operation === 'glyph'
      ? Object.freeze({kind: 'use', encoding: 'unicode', fallback: 'ascii'} as const)
      : Object.freeze({kind: 'use', encoding: operation} as const)
  return {facts, delivery, advice: Object.freeze({operation, support, reasons, action})}
}
