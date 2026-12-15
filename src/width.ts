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
