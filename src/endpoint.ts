const endpoints = ['file', 'pipe', 'tty', 'browser'] as const
export type Output = Readonly<{
  kind?: typeof endpoints[number] | undefined
  isTTY?: boolean | undefined
  endpoint?: Extract<Endpoint, {direction: 'output'}>
}>

// [LAW:types-are-the-program] Error 6 is a failed lookup on both pipes and ConPTY (F29).
export type ConsoleMode = Readonly<
  | {status: 'read'; flags: number}
  | {status: 'failed'; error: number}
  | {status: 'invalid' | 'unavailable'}
>
type Grid = Readonly<{columns: number; rows: number}>
type Handlers = Readonly<Partial<Record<string, string>>>
const transports = ['file', 'pipe', 'pty', 'conpty', 'wsl'] as const
type Widget = Readonly<{handlers?: Handlers | undefined; widget?: Grid | undefined; backend?: Grid | undefined}>
// [LAW:types-are-the-program] A connected widget is a recipient, separate from either endpoint's descriptors.
type Receiver = Widget & Readonly<{kind: 'widget'; handle: string}>
type Posix = {platform: 'posix'; isTTY?: boolean | undefined}
type Platform =
  | {platform: 'windows'; mode?: ConsoleMode | undefined}
  | Posix
  | (Widget & {platform: 'browser'})

export type Endpoint = Readonly<{
  handle: string
  transport?: typeof transports[number] | undefined
  process?: string | undefined
  display?: string | undefined
} & (
  | (Platform & {direction: 'input'})
  | (Exclude<Platform, Posix> & {direction: 'output'; destination?: 'replay' | undefined})
  | (Posix & {direction: 'output'; destination?: 'replay' | Receiver | undefined})
)>

// [LAW:parse-dont-validate] Keep an unattempted lookup distinct from an unavailable API.
function copyMode(mode: ConsoleMode | undefined): ConsoleMode | undefined {
  if (mode === undefined) return undefined
  const {status} = mode
  switch (status) {
    case 'invalid':
    case 'unavailable': return Object.freeze({status})
    case 'read': return Object.freeze({status, flags: dword(mode.flags)})
    case 'failed': return Object.freeze({status, error: dword(mode.error)})
    default: throw new TypeError('Invalid console mode result')
  }
}

function dword(value: number) {
  if (!Number.isInteger(value) || value < 0 || value > 0xffffffff) throw new TypeError('Expected an unsigned DWORD')
  return value
}

function copyGrid(grid: Grid | undefined) {
  if (grid === undefined) return undefined
  const {columns, rows} = grid
  if (![columns, rows].every(n => Number.isSafeInteger(n) && n >= 0)) throw new TypeError('Invalid cell dimensions')
  return Object.freeze({columns, rows})
}

function name(value: unknown) {
  if (typeof value !== 'string' || !value) throw new TypeError('Expected an endpoint or provider name')
  return value
}

function copyWidget(source: Widget): Widget {
  const {handlers, widget, backend} = source
  if (handlers !== undefined && (typeof handlers !== 'object' || Array.isArray(handlers))) {
    throw new TypeError('Expected named widget handlers')
  }
  const copy = handlers === undefined ? undefined : Object.freeze(Object.fromEntries(
    Object.entries(handlers).filter(([, provider]) => provider !== undefined).map(([operation, provider]) => [name(operation), name(provider)])))
  return {handlers: copy, widget: copyGrid(widget), backend: copyGrid(backend)}
}

function copyPlatform(source: Endpoint): Platform {
  const {platform} = source
  switch (platform) {
    case 'windows': return {platform, mode: copyMode(source.mode)}
    case 'posix': {
      const {isTTY} = source
      if (isTTY !== undefined && typeof isTTY !== 'boolean') throw new TypeError('Invalid descriptor TTY result')
      return {platform, isTTY}
    }
    case 'browser': return {platform, ...copyWidget(source)}
    default: throw new TypeError('Unknown endpoint platform')
  }
}

// [LAW:one-source-of-truth] A bridge can carry several streams. Only classify this writer.
function writer(host: Platform, transport: Endpoint['transport']): Output {
  const isTTY = host.platform === 'posix' ? host.isTTY : undefined
  if (transport === 'pipe' || transport === 'file') return {kind: transport, isTTY}
  if (host.platform === 'browser') return {kind: 'browser'}
  if (host.platform === 'posix' && transport === 'pty') return {kind: 'tty', isTTY}
  if (host.platform === 'windows' && host.mode?.status === 'read') return {kind: 'tty'}
  return {isTTY}
}

type Inspection = Endpoint & Readonly<{vt: boolean | undefined}> & (
  | {readonly direction: 'input'}
  | Readonly<{direction: 'output'; output: Output; processedOutput: boolean | undefined}>
)

// [LAW:effects-at-boundaries] The host owns OS calls, handlers, input grants and restoration.
export function inspectEndpoint<P extends Endpoint['platform'], D extends Endpoint['direction']>(
  source: Endpoint & {platform: P; direction: D}
): Extract<Inspection, {platform: P; direction: D}>
export function inspectEndpoint(source: Endpoint): Inspection {
  const {direction, handle, transport, process, display} = source
  if (transport !== undefined && !transports.includes(transport)) throw new TypeError('Unknown transport')
  const host = copyPlatform(source)
  const flags = host.platform === 'windows' && host.mode?.status === 'read' ? host.mode.flags : undefined
  // ENABLE_ECHO_INPUT shares its bit with ENABLE_VIRTUAL_TERMINAL_PROCESSING.
  const vt = flags === undefined ? undefined : (flags & (direction === 'input' ? 0x0200 : 0x0004)) !== 0
  const facts = {handle: name(handle), transport, vt,
    process: process === undefined ? undefined : name(process),
    display: display === undefined ? undefined : name(display)}
  if (direction === 'input') return Object.freeze({...facts, ...host, direction})
  if (direction !== 'output') throw new TypeError('Invalid output endpoint')
  const destination = source.destination
  if (destination !== undefined && destination !== 'replay' &&
      (host.platform !== 'posix' || destination?.kind !== 'widget')) throw new TypeError('Invalid output destination')
  const binding = host.platform === 'posix'
    ? {...host, destination: typeof destination === 'object'
      ? Object.freeze({...copyWidget(destination), kind: 'widget' as const, handle: name(destination.handle)}) : destination}
    : {...host, destination: destination === 'replay' ? destination : undefined}
  const processedOutput = flags === undefined ? undefined : (flags & 0x0001) !== 0
  const endpoint = Object.freeze({...binding, direction, handle: facts.handle, transport,
    ...(facts.display && {display: facts.display}), ...(facts.process && {process: facts.process})})
  const output = Object.freeze({...writer(host, transport), endpoint})
  return Object.freeze({...facts, ...endpoint, processedOutput, output})
}

// [LAW:domain-language] The writer can process or carry controls without establishing any display feature.
function controls<R extends string>(rule: R) {
  return Object.freeze({status: 'enabled', action: 'controls', rule} as const)
}

function literal<R extends string, S extends 'unknown' | 'disabled'>(rule: R, status: S) {
  return Object.freeze({status, action: 'literal', rule} as const)
}

// [LAW:domain-language] An ANSI recording can carry escapes but cannot answer a probe.
function replay() {
  return {status: 'replay', action: 'controls', rule: 'vt.replay'} as const
}

function processing(host: Extract<Inspection, {direction: 'output'}>, output: Output, outputOnly: boolean) {
  if (host.platform !== 'windows') {
    // [LAW:domain-language] F30–32. Only an explicit recipient connects a remote stream to a widget.
    const result = outputOnly ? replay()
      : typeof host.destination === 'object' || output.kind === 'browser' ? controls('vt.widget')
      : output.kind === 'tty' || !output.kind && output.isTTY === true ? controls('vt.terminal')
      : output.kind || output.isTTY === false ? literal('vt.redirected', 'disabled')
      : literal('vt.unmeasured', 'unknown')
    return Object.freeze({platform: host.platform, transport: host.transport, ...result})
  }
  const {mode, transport, processedOutput, vt} = host
  const evidence = {platform: host.platform, transport, mode, processedOutput, vt}
  // [LAW:single-enforcer] F29. A failed lookup cannot tell a verified pipe from a ConPTY bridge.
  const result = output.kind === 'pipe' || output.kind === 'file'
    ? outputOnly ? replay() : literal('vt.redirected', 'disabled')
    : mode?.status !== 'read' ? literal('vt.unmeasured', 'unknown')
    : !processedOutput ? literal('vt.unprocessed', 'disabled')
    : !vt ? literal('vt.disabled', 'disabled') : controls('vt.console')
  const delivery = result.status === 'enabled' && outputOnly ? replay() : result
  return Object.freeze({...evidence, ...delivery})
}

export type VTOutput = NonNullable<ReturnType<typeof processing>>

// [LAW:parse-dont-validate] Reconstruct the decision from the supplied writer facts, never a cached verdict.
export function observeOutput(value: Output) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new TypeError('Invalid output descriptor')
  const {endpoint, kind, isTTY} = value
  if (kind !== undefined && !endpoints.includes(kind)) throw new TypeError('Invalid endpoint kind')
  if (isTTY !== undefined && typeof isTTY !== 'boolean') throw new TypeError('Invalid TTY hint')
  if (endpoint === undefined) return {output: Object.freeze({kind, isTTY}) as Output}
  const host = inspectEndpoint(endpoint)
  if (host.direction !== 'output' || kind !== undefined && host.output.kind !== undefined && kind !== host.output.kind ||
      isTTY !== undefined && host.output.isTTY !== undefined && isTTY !== host.output.isTTY) throw new TypeError('Contradictory output endpoint')
  // [LAW:one-source-of-truth] Resolve the descriptor once. Replay stays output-only even if VT is disabled.
  const output = Object.freeze({...host.output, kind: host.output.kind ?? kind, isTTY: host.output.isTTY ?? isTTY})
  if (host.platform === 'posix') {
    const {kind, isTTY} = output
    if (kind === 'browser' || kind && isTTY !== undefined && (kind === 'tty') !== isTTY ||
        kind === 'file' && typeof host.destination === 'object') throw new TypeError('Contradictory POSIX descriptor')
  }
  // [LAW:one-source-of-truth] A pager changes the route, not the configured binding at its end.
  const receiver = typeof host.destination === 'object' ? host.destination
    : host.platform === 'browser' && output.kind === 'browser' && !host.destination
      ? Object.freeze({kind: 'widget' as const, handle: host.handle, handlers: host.handlers, widget: host.widget, backend: host.backend})
      : undefined
  return {output, host, receiver}
}

// [LAW:single-enforcer] The descriptor is shared. Each path supplies its own pager.
export function captureOutput({output, host, receiver}: ReturnType<typeof observeOutput>, viaPager: boolean) {
  const pager = viaPager && output.kind !== 'file'
  const outputOnly = !!host && (host.destination === 'replay' || pager)
  return {output, pager, outputOnly, receiver, vtOutput: host && processing(host, output, outputOnly)}
}
