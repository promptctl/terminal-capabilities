import {inspectEndpoint, type Endpoint} from './endpoint.js'

// [LAW:domain-language] The foreground reader and the owner of a terminal mode can be different programs.
export type InputHandle = Readonly<Endpoint & {direction: 'input'
  foreground: boolean | 'unknown'
  reader: 'caller' | 'other' | 'denied' | 'unknown'
  change?: 'allow' | 'deny'
} & (
  | {platform: 'posix'; termios?: Readonly<{canonical: boolean; echo: boolean; signals: boolean; vmin?: number; vtime?: number}>}
  | {platform: 'windows'}
)>

function observedMode(source: InputHandle, endpoint: Endpoint) {
  if (endpoint.direction !== 'input') throw new TypeError('Expected an input handle')
  if (endpoint.transport === 'file' || endpoint.transport === 'pipe') return 'nonterminal'
  if (endpoint.platform === 'windows') {
    // [LAW:domain-language] ENABLE_LINE_INPUT, ECHO_INPUT and PROCESSED_INPUT. VT input is independent.
    if (endpoint.mode?.status !== 'read') return 'unknown'
    const {flags} = endpoint.mode
    return flags & 2 ? 'line' : flags & 5 ? 'partial' : 'raw'
  }
  if (source.platform !== 'posix' || endpoint.platform !== 'posix') throw new TypeError('Expected a terminal input')
  if (endpoint.isTTY === false) return 'nonterminal'
  const mode = source.termios
  if (!mode) return 'unknown'
  const {canonical, echo, signals, vmin, vtime} = mode
  if (![canonical, echo, signals].every(flag => typeof flag === 'boolean')) throw new TypeError('Invalid termios flags')
  for (const value of [vmin, vtime]) {
    if (value !== undefined && (!Number.isInteger(value) || value < 0 || value > 255)) throw new TypeError('Invalid termios timing')
  }
  if (canonical) return 'line'
  if (echo || signals) return 'partial'
  // [LAW:domain-language] A polling read may return nothing. A larger minimum can wait for the next key.
  if (vmin === undefined || vtime === undefined) return 'unmeasured'
  return vmin === 1 && vtime === 0 ? 'raw' : 'partial'
}

function inspect(source: InputHandle, names: Set<string>) {
  const endpoint = inspectEndpoint(source)
  if (names.has(endpoint.handle)) throw new TypeError('Duplicate input handle')
  names.add(endpoint.handle)
  const mode = observedMode(source, endpoint)
  const {reader, foreground, change} = source
  if (!['caller', 'other', 'denied', 'unknown'].includes(reader) ||
      ![true, false, 'unknown'].includes(foreground) ||
      change !== undefined && change !== 'allow' && change !== 'deny') throw new TypeError('Invalid input ownership')
  const block = mode === 'nonterminal' ? 'mode.nonterminal' : foreground === false ? 'input.not-foreground'
    : reader !== 'caller' ? 'reader.' + reader
    : foreground === 'unknown' ? 'foreground.unknown'
    : mode === 'unknown' ? 'mode.unknown' : undefined
  const line = block ?? (mode === 'line' ? 'line' : 'mode.not-line')
  // [LAW:single-enforcer] A grant permits a transition. It is never needed to leave inherited state untouched.
  const raw = block ?? (mode === 'raw' ? 'inherited' : change === 'allow' ? 'acquire' :
    mode === 'unmeasured' ? 'mode.unknown' : change === 'deny' ? 'input.change-denied' : 'input.grant-required')
  // [LAW:effects-at-boundaries] Retain pairing facts locally, outside the shareable delivery report.
  const check = {mode, line, raw, endpoint}
  Object.defineProperty(check, 'endpoint', {enumerable: false})
  return Object.freeze(check)
}

// [LAW:effects-at-boundaries] The host binds the chosen descriptor and restores only an acquired mode.
export function selectInput(inputs: readonly InputHandle[]) {
  if (!Array.isArray(inputs)) throw new TypeError('Expected an array of input handles')
  const names = new Set<string>()
  const checks = Object.freeze(Array.from({length: inputs.length}, (_, index) => inspect(inputs[index]!, names)))
  const line = checks.findIndex(c => c.line === 'line')
  const raw = checks.findIndex(c => c.raw === 'inherited' || c.raw === 'acquire')
  function decline(mode: 'line' | 'raw') {
    const unknown = checks.some(check => ['reader.unknown', 'foreground.unknown', 'mode.unknown',
      'input.grant-required'].includes(check[mode]))
    return Object.freeze({kind: 'decline', cause: unknown ? 'input.unknown' : 'input.no-handle'} as const)
  }
  return Object.freeze({checks,
    line: line < 0 ? decline('line') : Object.freeze({kind: 'use', index: line, mode: 'line'} as const),
    raw: raw < 0 ? decline('raw') : Object.freeze({kind: 'use', index: raw,
      mode: checks[raw]!.raw === 'inherited' ? 'inherited' : 'acquire'} as const)})
}
