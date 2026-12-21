import {createCoordinatorUntil, type ProbeResult} from './coordinator.js'
import {createFramer} from './framer.js'
import {queryBytes, type RGB} from './replies.js'

// [LAW:effects-at-boundaries] The entry also runs in a browser with no Node declarations.
type Events = {
  on(event: 'error' | 'close', listener: () => void): void
  off(event: 'error' | 'close', listener: () => void): void
}
type Input = Events & {
  readonly isTTY?: boolean
  readonly isRaw: boolean
  readonly readable: boolean
  readonly readableLength: number
  readonly readableEncoding: string | null
  readableFlowing: boolean | null
  listenerCount(event: string): number
  setRawMode(value: boolean): void
  on(event: 'data', listener: (chunk: Uint8Array) => void): void
  off(event: 'data', listener: (chunk: Uint8Array) => void): void
  pause(): void
  unshift(chunk: Uint8Array): void
}
type Output = Events & {
  readonly isTTY?: boolean
  readonly writable: boolean
  readonly writableLength: number
  readonly writableCorked: number
  write(bytes: Uint8Array, callback: (error?: Error | null) => void): boolean
}
export type ColourStreams = Readonly<{input?: Input; output?: Output}>

type Clock = {
  performance: {now(): number}
  setTimeout(callback: () => void, ms: number): unknown
  clearTimeout(timer: unknown): void
}

type Missing = 'passive' | 'disabled' | 'dumb' | 'not-tty' | 'busy' | 'unresolved-reply' | 'timeout' | 'failed'
export type Sample =
  | {reason: 'reply'; rgb: RGB; possibleLateReply: false}
  | {reason: Missing; possibleLateReply: boolean}

function missing(reason: Missing, possibleLateReply = false): Sample {
  return {reason, possibleLateReply}
}

function sample(result: ProbeResult): Sample {
  if (result.kind === 'reply' && result.origin === 'ordered' && result.reply.kind === 'colour') {
    return {reason: 'reply', rgb: result.reply.rgb, possibleLateReply: false}
  }
  return missing(result.kind === 'timeout' ? 'timeout' : 'failed', result.possibleLateReply)
}

// [LAW:no-ambient-temporal-coupling] A queued write can fail after the read deadline.
// Node calls the callback before emitting the error. Keep that listener until delivery or error.
function send(output: Output, bytes: Uint8Array) {
  function done() {
    output.off('error', done)
    output.off('close', done)
  }
  output.on('error', done)
  output.on('close', done)
  try {
    output.write(bytes, error => { if (!error) done() })
  } catch (error) {
    done()
    throw error
  }
}

// [LAW:no-silent-failure] A failed mode reset must not cost the next reader its input.
function restore(input: Input, framer: ReturnType<typeof createFramer>, held: Uint8Array[]) {
  const failures: unknown[] = []
  function attempt(action: () => void) {
    try { action() } catch (error) { failures.push(error) }
  }
  if (input.readableFlowing) attempt(() => input.pause())
  attempt(() => input.off('data', framer.feed))
  if (input.isRaw) attempt(() => input.setRawMode(false))
  framer.flush()
  for (const span of held.reverse()) attempt(() => input.unshift(span))
  // pause() alone prevents the next ordinary data listener from starting.
  attempt(() => { input.readableFlowing = null })
  if (input.isRaw || failures.length) throw new AggregateError(failures, 'Unable to restore terminal input')
}

// [LAW:no-shared-mutable-globals] Only readColours owns this history. No cached colours.
// A new startup call cannot certify an ordering boundary after a missing reply (E40).
const history: {unresolved?: WeakSet<Input>} = {}

export async function readColours(streams: ColourStreams, request: 'both' | 'background',
  timeoutMs: number, clock: Clock = globalThis as unknown as Clock) {
  const ambient = () => (globalThis as {process?: {stdin: Input; stdout: Output}}).process
  const output = streams.output ?? ambient()?.stdout
  const skip = (reason: Missing) => {
    const absent = missing(reason, reason === 'unresolved-reply')
    return {foreground: absent, background: absent}
  }
  if (!output?.isTTY) return skip('not-tty')
  const input = streams.input ?? ambient()?.stdin
  if (!input?.isTTY) return skip('not-tty')
  if (history.unresolved?.has(input)) return skip('unresolved-reply')
  if (!input.readable || input.isRaw !== false || input.readableFlowing !== null || input.readableEncoding ||
      input.readableLength || input.listenerCount('data') || input.listenerCount('readable') ||
      !output.writable || output.writableLength || output.writableCorked) return skip('busy')

  const deadline = clock.performance.now() + timeoutMs
  const held: Uint8Array[] = []
  let failed = false
  const owner = createCoordinatorUntil({
    now: () => clock.performance.now(),
    schedule(at, expire) {
      const timer = clock.setTimeout(expire, Math.ceil(at - clock.performance.now()))
      return () => clock.clearTimeout(timer)
    },
    // [LAW:domain-language] A foreground pair and clean startup history are caller preconditions.
    inspect: () => ({paired: true, owned: !failed && input.isRaw && input.listenerCount('data') === 1 &&
      !input.listenerCount('readable') && output.writable, echo: !input.isRaw,
      buffered: input.readableLength ? 'pending' : 'empty', history: 'ordered',
      paste: framer.pasting, frameOpen: framer.pending !== 0}),
    claim(offer) {
      accept = offer
      return () => { accept = undefined }
    },
    write(query, begin, report) {
      if (begin()) {
        send(output, queryBytes(query))
        report('sent')
      }
      return () => {}
    }
  }, deadline)
  let accept: ((bytes: Uint8Array) => boolean) | undefined
  const framer = createFramer(frame => accept?.(frame) ?? false, bytes => held.push(bytes))

  function fail() {
    failed = true
    owner.retire()
  }

  for (const stream of [input, output]) {
    stream.on('error', fail)
    stream.on('close', fail)
  }
  try {
    try { input.setRawMode(true) } catch { fail() }
    if (failed || !input.isRaw) return skip('failed')
    input.on('data', framer.feed)
    const ask = (selector: 10 | 11) => owner.probe({kind: 'colour', selector}, {timeoutMs}).then(sample)
    const [foreground, background] = await Promise.all([
      request === 'both' ? ask(10) : missing('disabled'), ask(11)
    ])
    return {foreground, background}
  } finally {
    owner.close()
    if (owner.unresolved().length) (history.unresolved ??= new WeakSet()).add(input)
    // [LAW:no-ambient-temporal-coupling] The final offer can release its claim *inside* feed.
    // Wait for the suffix of that chunk before returning anything to the next reader.
    try {
      restore(input, framer, held)
    } finally {
      for (const stream of [input, output]) {
        stream.off('error', fail)
        stream.off('close', fail)
      }
    }
  }
}
