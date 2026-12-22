export type WidthGrid = Readonly<{id: string; columns: number; rows: number}>
export type WidthPosition = readonly [column: number, row: number]

export type WidthObservation = Readonly<{
  text: string
  column: number
  cells?: number
  cursor?: WidthPosition
  nextCursor?: WidthPosition
}>

export type WidthStrategyInput = {
  grid: WidthGrid
  row: number
  provider: string
  version: string
  unicode: string | null
  source: 'measured' | 'supplied'
  observations: readonly WidthObservation[]
}

export type WidthLookup = Readonly<{
  grid: WidthGrid
  row: number
  provider: string
  version: string
  unicode: string | null
  source: 'measured' | 'supplied'
  observations: readonly WidthObservation[]
  lookup: (query: {grid: string; row: number; column: number; text: string}) => WidthObservation | null
}>

function positive(value: number) { return Number.isSafeInteger(value) && value > 0 }
function copyPosition(value: WidthPosition): WidthPosition {
  if (value.length !== 2 || !value.every(positive)) throw new TypeError('Cursor positions use positive one-based column and row values')
  return Object.freeze([value[0], value[1]])
}

// [LAW:types-are-the-program] Scope every exact-text measurement to one named grid and starting row.
export function widthStrategy(input: WidthStrategyInput): WidthLookup {
  const {grid: suppliedGrid, row, provider, version, unicode, source} = input
  if (typeof suppliedGrid.id !== 'string' || !suppliedGrid.id || !positive(suppliedGrid.columns) || !positive(suppliedGrid.rows) || !positive(row) || row > suppliedGrid.rows) {
    throw new TypeError('A width strategy needs a named grid and an in-grid starting row')
  }
  if (typeof provider !== 'string' || !provider || typeof version !== 'string' || !version ||
      (unicode !== null && (typeof unicode !== 'string' || !unicode)) || !['measured', 'supplied'].includes(source)) {
    throw new TypeError('A width strategy needs provider, version, Unicode (or null), and source metadata')
  }
  const grid = Object.freeze({id: suppliedGrid.id, columns: suppliedGrid.columns, rows: suppliedGrid.rows})
  const byKey = new Map<string, WidthObservation>()
  const observations = input.observations.map(item => {
    if (typeof item.text !== 'string' || !positive(item.column) || item.column > grid.columns ||
        (item.cells !== undefined && (!Number.isSafeInteger(item.cells) || item.cells < 0))) {
      throw new TypeError('Each observation needs exact text, an in-grid column, and a nonnegative cell count when known')
    }
    const key = JSON.stringify([item.text, item.column])
    if (byKey.has(key)) throw new TypeError('Duplicate text and column observation')
    const copy = Object.freeze({text: item.text, column: item.column, ...(item.cells === undefined ? {} : {cells: item.cells}),
      ...(item.cursor === undefined ? {} : {cursor: copyPosition(item.cursor)}),
      ...(item.nextCursor === undefined ? {} : {nextCursor: copyPosition(item.nextCursor)})})
    byKey.set(key, copy)
    return copy
  })
  const snapshot = Object.freeze(observations)
  const lookup = ({grid: id, row: atRow, column, text}: {grid: string; row: number; column: number; text: string}) =>
    id === grid.id && atRow === row ? byKey.get(JSON.stringify([text, column])) ?? null : null
  return Object.freeze({grid, row, provider, version, unicode, source, observations: snapshot, lookup})
}

export type WidthProvider = Readonly<{
  name: string
  version: string
  measure: (text: string) => number | undefined
}>

export type WidthContext = Readonly<{
  id: string
  font: string
  providers: readonly WidthProvider[]
}>
export type WidthSample = Readonly<{text: string; cells: number}>
export type WidthPrediction =
  | Readonly<{action: 'fit' | 'edge' | 'reflow'; cells: number}>
  | Readonly<{action: 'plain'; reason: 'grid' | 'controls' | 'insufficient' | 'incompatible' | 'disagreement' | 'unmeasured' | 'stale'}>

type Geometry = import('./geometry.js').Geometry
const controls = /[\x00-\x1f\x7f-\x9f]/

function count(value: number) {
  if (!Number.isSafeInteger(value) || value < 0) throw new TypeError('Expected a nonnegative cell count')
  return value
}

function bindWidth(provider: WidthProvider) {
  const {name, version, measure} = provider
  if (!name || !version || typeof measure !== 'function') throw new TypeError('Expected a named, versioned width provider')
  // [LAW:no-ambient-temporal-coupling] A method can consult its receiver, including a changed version.
  const current = () => provider.version === version && provider.name === name
  return {name, version, current, measure(text: string) {
    const cells = measure.call(provider, text)
    return cells === undefined ? undefined : count(cells)
  }}
}

// [LAW:domain-language] The observations are advances in the interior, never cursor columns at a wrap.
export function calibrateWidth(geometry: Geometry, context: WidthContext, samples: readonly WidthSample[]) {
  const {id, font} = context
  if (!id || !font) throw new TypeError('Expected a grid identity and font revision')
  const {columns, rows, target} = geometry
  const candidates = context.providers.map(bindWidth)
  const calibration = samples.map(({text, cells}) => {
    if (!text || controls.test(text)) throw new TypeError('Expected printable calibration text')
    return {text, cells: count(cells)}
  })
  const usable = columns !== undefined && calibration.length > 0 &&
    calibration.every(s => s.cells < columns) && calibration.some(s => s.cells > 0)
  function compare(provider: ReturnType<typeof bindWidth>) {
    if (!usable) return 'insufficient'
    let complete = true
    for (const {text, cells} of calibration) {
      const predicted = provider.measure(text)
      if (predicted === undefined) complete = false
      else if (predicted !== cells) return 'incompatible'
    }
    return complete ? 'compatible' : 'insufficient'
  }
  const evidence = candidates.map(compare)
  const matches = candidates.filter((_, index) => evidence[index] === 'compatible')
  const current = () => candidates.every(p => p.current())
  const compatible = Object.freeze(matches.map(({name, version}) => Object.freeze({name, version})))

  // [LAW:no-ambient-temporal-coupling] Equal dimensions alone cannot identify a rendering context.
  function appliesTo(grid: Geometry, next: WidthContext) {
    return current() && geometry.recipient === grid.recipient && target === grid.target && columns === grid.columns && rows === grid.rows &&
      id === next.id && font === next.font && next.providers.length === candidates.length &&
      candidates.every(({name, version}, i) =>
        name === next.providers[i]?.name && version === next.providers[i]?.version)
  }

  function predict(text: string, column: number): WidthPrediction {
    if (columns === undefined) return {action: 'plain', reason: 'grid'}
    if (!positive(column) || column > columns) throw new RangeError('Expected an in-grid starting column')
    if (controls.test(text)) return {action: 'plain', reason: 'controls'}
    if (!usable || !candidates.length) return {action: 'plain', reason: 'insufficient'}
    const [first, ...peers] = matches
    if (!first) return {action: 'plain', reason: evidence.includes('insufficient') ? 'insufficient' : 'incompatible'}
    const cells = first.measure(text)
    if (cells === undefined) return {action: 'plain', reason: 'unmeasured'}
    for (const provider of peers) {
      const width = provider.measure(text)
      if (width === undefined) return {action: 'plain', reason: 'unmeasured'}
      if (cells !== width) return {action: 'plain', reason: 'disagreement'}
    }
    // [LAW:verifiable-goals] Reaching the edge makes the next position uncertain even with a known advance (E130b).
    const available = columns - column + 1
    return {cells, action: cells < available ? 'fit' : cells === available ? 'edge' : 'reflow'}
  }
  function measure(text: string, column = 1): WidthPrediction {
    const result = current() && predict(text, column)
    return result && current() ? result : {action: 'plain', reason: 'stale'}
  }
  return Object.freeze({id, font, geometry, compatible, appliesTo, measure})
}

export type CalibratedWidth = ReturnType<typeof calibrateWidth>
