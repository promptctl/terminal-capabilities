import {capture, sameScope, type Capture, type Observation, type Operation} from './evidence.js'
import type {Geometry} from './geometry.js'
import {planText} from './text.js'
import type {WidthContext, WidthGrid} from './width.js'

export type RenderedText = Readonly<{
  text: string
  decoded?: string
  selection?: string
  copied?: string
  resolvedGlyphs?: readonly number[]
  shaping?: Readonly<{observed: string; reference: string; contrast: string}>
  bidi?: Readonly<{positions: readonly number[]; reference: readonly number[]}>
}>
export type TextRenderer = Readonly<{
  grid: WidthGrid
  font?: string
  glyphs?: Readonly<Record<string, number | null>>
  samples?: readonly RenderedText[]
}>

type Property = Extract<Operation, `text.${string}`>
type Claim = Readonly<{operation: Property; value: boolean}>

// [LAW:domain-language] Compare the order of distinct single-line positions, independent of font metrics.
function order(coordinates: readonly number[], length: number) {
  const values = Array.from(coordinates)
  if (values.length !== length || new Set(values).size !== length || !values.every(Number.isFinite)) return
  return Array.from(values, (_, i) => i).sort((a, b) => values[a]! - values[b]!).join(',')
}

function derive(text: string, row: RenderedText, visual: boolean) {
  const {decoded, selection, copied, resolvedGlyphs, shaping, bidi} = row
  if (typeof text !== 'string' || !text) throw new TypeError('Expected an exact text sample')
  const claims: Claim[] = []
  function match(operation: Property, actual: string | undefined) {
    if (actual === undefined) return
    if (typeof actual !== 'string') throw new TypeError('Expected observed text')
    claims.push({operation, value: actual === text})
  }
  match('text.decode', decoded)
  match('text.selection', selection)
  match('text.copy', copied)
  if (!visual) return claims
  if (resolvedGlyphs !== undefined) {
    const ids = Array.from(resolvedGlyphs)
    if (!ids.every(validGlyph)) throw new TypeError('Expected nonnegative glyph IDs')
    claims.push({operation: 'text.glyph', value: ids.length > 0 && !ids.includes(0)})
  }
  // [LAW:verifiable-goals] F61. Different ink alone does not identify a joined form.
  if (shaping) {
    const {observed, reference, contrast} = shaping
    if ([observed, reference, contrast].every(s => typeof s === 'string' && s.length) &&
        reference !== contrast && (observed === reference || observed === contrast)) {
      claims.push({operation: 'text.shaping', value: observed === reference})
    }
  }
  if (bidi) {
    const length = [...text].length
    const reference = order(bidi.reference, length)
    const observed = order(bidi.positions, length)
    const logical = Array.from({length}, (_, i) => i).join(',')
    if (reference && reference !== logical && (observed === reference || observed === logical)) {
      claims.push({operation: 'text.bidi', value: observed === reference})
    }
  }
  return claims
}

function validGlyph(id: number) { return Number.isSafeInteger(id) && id >= 0 }

// [LAW:one-source-of-truth] Add exact observations to the existing text planner so policy and conflicts survive.
export function rendererPlan(geometry: Geometry, context: WidthContext | undefined, input: Capture | undefined,
  renderer: TextRenderer | undefined) {
  if (!input && !renderer) return
  const base = input ?? capture({output: {}})
  const {id, columns, rows} = renderer?.grid ?? {}
  const revision = renderer?.font
  const recipients = [geometry.recipient, base.scope?.recipient, base.receiver?.handle, context?.id]
  const applicable = renderer && id && recipients.every(handle => handle === undefined || handle === id) &&
    columns === geometry.columns && rows === geometry.rows && (!context || !revision || revision === context.font)
  const font = applicable && revision ? revision : undefined
  const glyphs = new Map<string, number | null>()
  const mappings = font && renderer?.glyphs
  if (mappings) {
    for (const [symbol, id] of Object.entries(mappings)) {
      if ([...symbol].length !== 1 || (id !== null && !validGlyph(id))) throw new TypeError('Expected one character per font mapping')
      glyphs.set(symbol, id || null)
    }
  }
  const readings = new Map<string, Claim[]>()
  if (applicable) {
    for (const row of renderer.samples ?? []) {
      const sample = row.text
      const claims = readings.get(sample) ?? []
      claims.push(...derive(sample, row, !!font))
      readings.set(sample, claims)
    }
  }
  return (sample: string, critical?: {ascii: string}, writer: Capture = base) => {
    // [LAW:one-source-of-truth] Keep the captured renderer readings, but apply the selected writer's policy.
    const paired = !base.scope || (writer.scope && sameScope(base.scope, writer.scope))
    const same = paired && [writer.scope?.recipient, writer.receiver?.handle].every(handle => !handle || handle === id)
    const scope = writer.scope ?? Object.freeze({target: geometry.target, recipient: id || geometry.target, generation: 0})
    const fontGlyph = same ? glyphs.get(sample) : undefined
    const claims = same ? readings.get(sample) ?? [] : []
    const observations = [...writer.observations]
    if (writer !== base && base.scope && paired) {
      for (const entry of base.observations) {
        if (entry.operation === 'glyph' || entry.operation.startsWith('text.')) observations.push(entry)
      }
    }
    function add({operation, value}: Claim, source: Observation['source']) {
      observations.push(Object.freeze({scope, sample, source, operation, value, kind: 'support', when: 'before'}))
    }
    for (const claim of claims) add(claim, 'measurement')
    // A nominal miss says nothing about fallback fonts. A resolved run takes precedence over the map.
    if (fontGlyph && !claims.some(c => c.operation === 'text.glyph')) add({operation: 'text.glyph', value: true}, 'provider')
    const facts = observations.length === writer.observations.length ? writer
      : Object.freeze({...writer, scope, observations: Object.freeze(observations)})
    return Object.freeze({...planText(facts, sample, critical), font: same ? font : undefined, fontGlyph, observations: facts.observations})
  }
}
