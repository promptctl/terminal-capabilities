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
