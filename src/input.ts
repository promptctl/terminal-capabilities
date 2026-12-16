import {inspectEndpoint, type Endpoint} from './endpoint.js'

// [LAW:domain-language] The foreground reader and the owner of a terminal mode can be different programs.
export type InputHandle = Readonly<Endpoint & {direction: 'input'
  foreground: boolean | 'unknown'
  reader: 'caller' | 'other' | 'denied' | 'unknown'
  change?: 'allow' | 'deny'
} & (
  | {platform: 'posix'; termios?: Readonly<{canonical: boolean; echo: boolean; signals: boolean}>}
  | {platform: 'windows'}
)>

function observedMode(source: InputHandle) {
  const endpoint = inspectEndpoint(source)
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
  const {canonical, echo, signals} = mode
  if (![canonical, echo, signals].every(flag => typeof flag === 'boolean')) throw new TypeError('Invalid termios flags')
  return canonical ? 'line' : echo || signals ? 'partial' : 'raw'
}

function inspect(source: InputHandle) {
  const mode = observedMode(source)
  const {reader, foreground, change} = source
  if (!['caller', 'other', 'denied', 'unknown'].includes(reader) ||
      ![true, false, 'unknown'].includes(foreground) ||
      change !== undefined && change !== 'allow' && change !== 'deny') throw new TypeError('Invalid input ownership')
  const block = reader !== 'caller' ? 'reader.' + reader : foreground !== true ? 'input.not-foreground'
    : mode === 'line' || mode === 'raw' ? undefined : 'mode.' + mode
  const line = block ?? (mode === 'line' ? 'line' : 'mode.not-line')
  // [LAW:single-enforcer] A grant permits a transition. It is never needed to leave inherited state untouched.
  const raw = block ?? (mode === 'raw' ? 'inherited' : change === 'allow' ? 'acquire' :
    change === 'deny' ? 'input.change-denied' : 'input.grant-required')
  return Object.freeze({mode, line, raw})
}

// [LAW:effects-at-boundaries] The host binds the chosen descriptor and restores only an acquired mode.
export function selectInput(inputs: readonly InputHandle[]) {
  if (!Array.isArray(inputs)) throw new TypeError('Expected an array of input handles')
  const names = new Set<string>()
  const checks = Object.freeze(Array.from({length: inputs.length}, (_, index) => {
    const source = inputs[index]!
    if (names.has(source.handle)) throw new TypeError('Duplicate input handle')
    names.add(source.handle)
    return inspect(source)
  }))
  const line = checks.findIndex(c => c.line === 'line')
  const raw = checks.findIndex(c => c.raw === 'inherited' || c.raw === 'acquire')
  const decline = Object.freeze({kind: 'decline'} as const)
  return Object.freeze({checks,
    line: line < 0 ? decline : Object.freeze({kind: 'use', index: line, mode: 'line'} as const),
    raw: raw < 0 ? decline : Object.freeze({kind: 'use', index: raw,
      mode: checks[raw]!.raw === 'inherited' ? 'inherited' : 'acquire'} as const)})
}
