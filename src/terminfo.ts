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
  const RGB = describe('RGB', 'boolean')
  function summary(selected?: string) {
    return Object.freeze({status, matches: selected === undefined || term === selected, colors, RGB})
  }
  return Object.freeze({term, origin, status, lookup, summary})
}

// [LAW:domain-language] A local profile describes the writer. It cannot grant delivery (F32, F33).
export function terminfoDepth(entry: ReturnType<typeof describeTerminfo>, term?: string) {
  const profile = entry.summary(term)
  if (!profile.matches) return undefined
  const rgb = profile.RGB.result
  if (rgb.status === 'value' && rgb.value === true) return 'rgb'
  const colors = profile.colors.result
  if (colors.status !== 'value' || typeof colors.value !== 'number') return undefined
  if (colors.value >= 256) return 'indexed'
  if (colors.value >= 8) return 'basic'
  return undefined
}
