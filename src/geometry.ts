import type {Output} from './endpoint.js'
import {display} from './decision.js'
import {prepareWriter, type WriterFacts} from './evidence.js'
import type {WindowMeasure} from './replies.js'
import type {SessionSnapshot} from './session.js'

const sources = ['writer', 'controlling', 'child', 'pane', 'client', 'widget', 'window', 'estimate'] as const
type Source = typeof sources[number]
type Cells = Readonly<{columns: number; rows: number}>
type Pixels = Readonly<{width: number; height: number; unit: 'pty' | 'css' | 'device'}>

// [LAW:types-are-the-program] Only an independently controlled visual estimate can supply fractional cells.
export type GeometrySample = Readonly<{cells?: Cells; pixels?: Pixels; cellPixels?: Pixels} & (
  | {source: Exclude<Source, 'estimate'>}
  | {source: 'estimate'; status: 'complete' | 'clipped' | 'missing'}
)>

function pixels(value: Pixels | undefined) {
  if (value === undefined) return
  const {width, height, unit} = value
  if (!['pty', 'css', 'device'].includes(unit) || ![width, height].every(n => Number.isFinite(n) && n >= 0)) {
    throw new TypeError('Invalid pixel dimensions or unit')
  }
  return width && height ? Object.freeze({width, height, unit}) : undefined
}

function sample(input: GeometrySample) {
  const {source, cells} = input
  const status = source === 'estimate' ? input.status : undefined
  if (!sources.includes(source) || (source === 'estimate' && !['complete', 'clipped', 'missing'].includes(input.status))) {
    throw new TypeError('Invalid geometry observer')
  }
  const measured = source !== 'estimate' || status === 'complete'
  let grid: Cells | undefined
  if (cells && measured) {
    const {columns, rows} = cells
    if (![columns, rows].every(n => n >= 0 && (source === 'estimate' ? Number.isFinite(n) : Number.isSafeInteger(n)))) {
      throw new TypeError('Invalid cell dimensions')
    }
    if (columns && rows) grid = Object.freeze({columns, rows})
  }
  return Object.freeze({source, status, cells: grid, pixels: measured ? pixels(input.pixels) : undefined,
    cellPixels: measured ? pixels(input.cellPixels) : undefined})
}

type Sizes = Partial<Record<Source, ReturnType<typeof sample>>>
export function copySizes(samples: readonly GeometrySample[]): Readonly<Sizes> {
  const result: Sizes = {}
  for (const input of samples) {
    const saved = sample(input)
    if (result[saved.source]) throw new TypeError('Duplicate geometry observer')
    result[saved.source] = saved
  }
  return Object.freeze(result)
}

// [LAW:domain-language] E58b has three simultaneous grids. Neither CPR nor rounded pixels select one.
export function readGeometry(view: SessionSnapshot, at = 0) {
  function reported(measure: WindowMeasure) {
    const reply = view.read({kind: 'window', measure}, at)?.reply
    if (reply?.kind === 'window' && reply.width && reply.height) return reply
    return
  }
  const grid = reported('cells')
  const extent = (measure: 'pixels' | 'cellPixels') => {
    const result = reported(measure)
    return result && Object.freeze({width: result.width, height: result.height, unit: 'reported'} as const)
  }
  return Object.freeze({scope: view.input.scope, generation: view.generation, at, supplied: view.sizes(at),
    reported: Object.freeze({cells: grid && Object.freeze({columns: grid.width, rows: grid.height}),
      pixels: extent('pixels'), cellPixels: extent('cellPixels')})})
}

export type GeometryWriter = Output & Readonly<{
  columns?: number | undefined
  rows?: number | undefined
  pixels?: Pixels
  cellPixels?: Pixels
}>
export type GeometryTarget = Exclude<Source, 'estimate'>
type Report = ReturnType<typeof readGeometry>['reported']
type Reason = 'missing' | 'redirected' | 'unattributed' | 'inactive' | 'conflict'
type Measurement<T> = Readonly<{value: T; source: GeometryTarget | 'report'} | {value: undefined; reason: Reason}>

function measurement<T>(value: T | undefined, source: GeometryTarget | 'report', reason: Reason): Measurement<T> {
  return value === undefined ? Object.freeze({value: undefined, reason}) : Object.freeze({value, source})
}

function select(target: GeometryTarget, evidence: {
  recipient?: string | undefined
  observed?: Sizes[Source]
  reports?: Report
  attributed?: (key: WindowMeasure) => boolean
  unavailable?: Reason
}) {
  const {observed, reports, attributed, unavailable = 'missing'} = evidence
  const reason = (key: WindowMeasure) => reports?.[key] ? 'unattributed' : unavailable
  const grid = observed?.cells
  const reply = attributed?.('cells') ? reports?.cells : undefined
  const conflict = grid && reply && (grid.columns !== reply.columns || grid.rows !== reply.rows)
  const cells = measurement(conflict ? undefined : grid ?? reply, grid ? target : 'report',
    conflict ? 'conflict' : reason('cells'))
  function extent(key: 'pixels' | 'cellPixels') {
    // [LAW:domain-language] A reported pixel has no declared CSS or device scale. Prefer the measured unit.
    const local = observed?.[key]
    return measurement(local ?? (attributed?.(key) ? reports?.[key] : undefined),
      local ? target : 'report', reason(key))
  }
  return Object.freeze({target, ...(evidence.recipient && {recipient: evidence.recipient}), columns: cells.value?.columns, rows: cells.value?.rows,
    cells, pixels: extent('pixels'), cellPixels: extent('cellPixels')})
}
export type Geometry = ReturnType<typeof select>

function unavailableWriter(input: WriterFacts) {
  if (input.vtOutput?.rule === 'vt.unmeasured') return 'missing'
  if (!display(input) || input.output.kind === 'pipe' || input.output.kind === 'file') return 'redirected'
  return undefined
}

// [LAW:effects-at-boundaries] Read just this output. A pipe may have an explicitly bound widget.
export function detectGeometry(writer: GeometryWriter): Geometry {
  return writerGeometry(prepareWriter({output: writer}).input, writer)
}

export function writerGeometry(input: WriterFacts, writer: GeometryWriter): Geometry {
  const widget = input.receiver !== undefined || input.output.kind === 'browser'
  const target = widget ? 'widget' : 'writer'
  const unavailable = widget && display(input) ? undefined : unavailableWriter(input)
  if (unavailable) return select(target, {unavailable})
  const forwarded = input.receiver && input.output.kind !== 'browser'
  // [LAW:no-ambient-temporal-coupling] A direct browser measurement supersedes its original descriptor as a pair.
  const current = forwarded ? {} : writer
  const {columns, rows} = current
  const captured = input.receiver?.widget
  const grid = columns === undefined && rows === undefined ? captured : undefined
  const cells = columns !== undefined && rows !== undefined ? {columns, rows} : grid
  const {pixels, cellPixels} = current
  return select(target, {recipient: input.receiver?.handle, observed: sample({source: target, ...(cells && {cells}),
    ...(pixels && {pixels}), ...(cellPixels && {cellPixels})})})
}

// [LAW:domain-language] A widget can be behind a bridge. A report at the writer
// cannot complete its grid unless this host has attributed it to the same receiver.
export function refineGeometry(view: SessionSnapshot, grid: Geometry): Geometry {
  if (view.status !== 'attached' || !grid.cells.value &&
      grid.cells.reason !== 'missing' && grid.cells.reason !== 'unattributed') return grid
  const {path} = view.input
  const at = grid.target === 'writer' || path === 'direct' ? 0 :
    grid.target === 'widget' && typeof path === 'object' && 'hops' in path && path.end === 'display'
      ? path.hops.length : undefined
  if (at === undefined) return grid
  const {reported} = readGeometry(view, at)
  if (!reported.cells && !reported.pixels && !reported.cellPixels) return grid
  const extent = (value: Geometry['pixels']['value']) => value?.unit === 'reported' ? undefined : value
  const observed = {source: grid.target, status: undefined, cells: grid.cells.value,
    pixels: extent(grid.pixels.value), cellPixels: extent(grid.cellPixels.value)}
  return select(grid.target, {recipient: grid.recipient, observed, reports: reported,
    attributed: measure => view.read({kind: 'window', measure}, at)?.responder === at})
}

// [LAW:no-ambient-temporal-coupling] The session owns resize order. Never refill invalidated samples from attachment facts.
export function selectGeometry(view: SessionSnapshot, target: GeometryTarget,
  position: number | {responder: number} = 0): Geometry {
  const at = typeof position === 'number' ? position : position.responder
  if (view.status !== 'attached') return select(target, {unavailable: 'inactive'})
  const unavailable = target === 'writer' && unavailableWriter(view.input)
  if (unavailable) return select(target, {unavailable})
  const {supplied, reported} = readGeometry(view, at)
  // [LAW:domain-language] A hop identifies the observation point. Only an explicit binding identifies the target.
  return select(target, {recipient: target === 'widget' ? view.input.receiver?.handle : undefined,
    observed: supplied[target], reports: reported, attributed: measure =>
    typeof position !== 'number' && view.read({kind: 'window', measure}, at)?.responder === at})
}
