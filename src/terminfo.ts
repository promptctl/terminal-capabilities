// [LAW:types-are-the-program] A provider may know a name exists without revealing its value.
// A collapsed curses sentinel carries less information than an explicit cancellation.
const states = ['absent', 'cancelled', 'unavailable', 'unknown-name', 'wrong-type', 'present'] as const
export type Capability = boolean | number | string | Readonly<{status: typeof states[number]}>
type Values = Readonly<Record<string, Capability>>
export type Terminfo = Readonly<{term: string; origin: string} & (
  | {status: 'found'; values: Values; corrections?: Values}
  | {status: 'missing' | 'failed' | 'unavailable'}
)>

type Result =
  | Readonly<{status: 'value'; value: string | number | boolean}>
  | Readonly<{status: typeof states[number] | 'unqueried' | 'missing' | 'failed'}>

// [LAW:parse-dont-validate] Own a normalised subset. Strings remain inert, including parameterised controls.
function entries(values: Values) {
  const table = new Map<string, Result>()
  for (const [name, item] of Object.entries(values)) {
    if (!name) throw new TypeError('Missing capability name')
    if (typeof item === 'string' || typeof item === 'boolean' ||
        (typeof item === 'number' && Number.isSafeInteger(item) && item >= 0)) {
      table.set(name, Object.freeze({status: 'value', value: item}))
    } else if (item && typeof item === 'object') {
      const {status} = item
      if (!states.includes(status)) throw new TypeError('Invalid capability result')
      table.set(name, Object.freeze({status}))
    } else throw new TypeError('Invalid capability result')
  }
  return table
}

type Expected = 'string' | 'number' | 'boolean'
function typed(item: Result, expected?: Expected): Result {
  return item.status === 'value' && expected && typeof item.value !== expected
    ? Object.freeze({status: 'wrong-type'}) : item
}

export function describeTerminfo(source: Terminfo) {
  const {term, origin, status} = source
  if (!term || typeof term !== 'string' || !origin || typeof origin !== 'string' ||
      !['found', 'missing', 'failed', 'unavailable'].includes(status)) {
    throw new TypeError('Invalid terminal description')
  }
  const original = status === 'found' ? entries(source.values) : new Map<string, Result>()
  const changes = status === 'found' ? entries(source.corrections ?? {}) : new Map<string, Result>()
  const missing: Result = Object.freeze({status: status === 'found' ? 'unqueried' : status})
  // [LAW:single-enforcer] Only lookup resolves corrections. Preserve the provider value even on a type mismatch.
  function lookup(name: string, expected?: Expected) {
    const first = original.get(name) ?? missing
    const current = changes.get(name) ?? first
    const result = typed(current, expected)
    return Object.freeze({original: first, corrected: changes.has(name), result})
  }
  // [LAW:effects-at-boundaries] The shareable explanation excludes database paths and control strings.
  function describe(name: string, expected: 'number' | 'boolean') {
    const {original, corrected, result} = lookup(name, expected)
    return Object.freeze({original: typed(original, expected), corrected, result})
  }
  const colors = describe('colors', 'number')
  const Tc = describe('Tc', 'boolean')
  // [LAW:effects-at-boundaries] Report the meaning of a channel tuple or template, never its contents.
  function indicator(item: Result) {
    if (item.status !== 'value') return item.status
    const value = item.value
    if (typeof value === 'boolean') return value ? 'flag' : 'off'
    const channels = typeof value === 'number' ? [value] :
      /^[0-9]{1,2}\/[0-9]{1,2}\/[0-9]{1,2}$/.test(value) ? value.split('/').map(Number) : []
    if (!channels.length || channels.some(n => n < 1)) return 'invalid'
    return channels.every(n => n >= 8) ? 'full' : 'reduced'
  }
  const rgb = lookup('RGB')
  const RGB = Object.freeze({original: indicator(rgb.original), corrected: rgb.corrected, result: indicator(rgb.result)})
  function template(name: string) {
    const {original, corrected, result} = lookup(name, 'string')
    const status = (item: Result) => item.status !== 'value' ? item.status :
      typeof item.value !== 'string' ? 'wrong-type' : item.value ? 'template' : 'empty'
    return Object.freeze({original: status(original), corrected, result: status(result)})
  }
  const setrgbf = template('setrgbf')
  const setrgbb = template('setrgbb')
  function summary(selected?: string) {
    return Object.freeze({status, matches: selected === undefined || term === selected, colors, RGB, Tc, setrgbf, setrgbb})
  }
  return Object.freeze({term, origin, status, lookup, summary})
}

// [LAW:domain-language] A matched local description advertises an encoder, not its delivery (F54).
export function terminfoDepth(entry: ReturnType<typeof describeTerminfo>, term?: string) {
  const {matches, RGB, colors, Tc, setrgbf, setrgbb} = entry.summary(term)
  if (!matches) return undefined
  const count = colors.result.status === 'value' && typeof colors.result.value === 'number'
    ? colors.result.value : undefined
  if (Tc.result.status === 'value' && Tc.result.value === true) return {level: 'rgb', source: 'terminfo.Tc'} as const
  if (setrgbf.result === 'template' && setrgbb.result === 'template') return {level: 'rgb', source: 'terminfo.setrgb'} as const
  if (RGB.result === 'flag' || RGB.result === 'full') return {level: 'rgb', source: 'terminfo.RGB'} as const
  if (count === undefined) return undefined
  if (count >= 16777216 && RGB.result !== 'reduced' && RGB.result !== 'invalid') return {level: 'rgb', source: 'terminfo.direct'} as const
  if (count >= 256) return {level: 'indexed', source: 'terminfo.colors'} as const
  if (count >= 8) return {level: 'basic', source: 'terminfo.colors'} as const
  return undefined
}
