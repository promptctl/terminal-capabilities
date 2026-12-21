import {readColours, type ColourStreams, type Sample} from './colour-streams.js'
import {variant} from './theme.js'
import {channel, paletteIndex} from './replies.js'

type Environment = Readonly<Record<string, string | undefined>>
type PassiveOptions = Readonly<{env?: Environment}>
export type ColourOptions = PassiveOptions & ColourStreams & Readonly<{
  query?: 'when-safe' | 'never'
  timeoutMs?: number
}>

// [LAW:effects-at-boundaries] An explicit environment replaces the ambient one, even when empty.
function environment({env}: PassiveOptions) {
  return env ?? (globalThis as {process?: {env: Environment}}).process?.env ?? {}
}

// [LAW:parse-dont-validate] The two- and three-field forms describe indices, never RGB.
function hints(value: string | undefined) {
  const fields = value?.split(';').map(field => field.trim())
  const valid = fields && (fields.length === 2 || fields.length === 3) &&
    fields.every(field => field === 'default' || (/^\d{1,3}$/.test(field) && paletteIndex(Number(field))))
  const index = (field: string) => field === 'default' ? null : Number(field)
  return Object.freeze({foreground: valid ? index(fields[0]!) : null, background: valid ? index(fields.at(-1)!) : null})
}

// [LAW:single-enforcer] Only a report supplies RGB. F105 keeps a conflicting index visible.
function colours(indices: ReturnType<typeof hints>, foreground: Sample, background: Sample) {
  const hex = (sample: Sample) => sample.reason === 'reply'
    ? '#' + sample.rgb.map(c => Math.round(255 * channel(c)).toString(16).padStart(2, '0')).join('')
    : null
  const index = indices.background
  const decision = background.reason === 'reply'
    ? {theme: variant(background.rgb), source: 'OSC 11'} as const
    : index !== null && index <= 15
      ? {theme: index <= 6 || index === 8 ? 'dark' : 'light', source: 'COLORFGBG'} as const
      : {theme: 'neutral', source: 'unknown'} as const
  return Object.freeze({
    foreground: hex(foreground), background: hex(background), ...decision, indices,
    reasons: Object.freeze({foreground: foreground.reason, background: background.reason}),
    possibleLateReply: foreground.possibleLateReply || background.possibleLateReply
  })
}

export type TerminalColours = ReturnType<typeof colours>

/** Read COLORFGBG hints without opening streams or waiting for replies. */
export function detectColoursSync(options: PassiveOptions = {}): TerminalColours {
  const passive = {reason: 'passive', possibleLateReply: false} as const
  return colours(hints(environment(options).COLORFGBG), passive, passive)
}

async function detect(options: ColourOptions, request: 'both' | 'background') {
  const env = environment(options)
  const indices = hints(env.COLORFGBG)
  const {timeoutMs = 100, query = 'when-safe'} = options
  if (!Number.isFinite(timeoutMs) || timeoutMs < 0 || timeoutMs > 2147483647) {
    throw new RangeError('Invalid colour query timeout')
  }
  if (query !== 'when-safe' && query !== 'never') throw new TypeError('Invalid colour query policy')
  const reason = query === 'never' || !timeoutMs ? 'disabled' : env.TERM === 'dumb' ? 'dumb' : undefined
  if (reason) {
    const skip = {reason, possibleLateReply: false} as const
    return colours(indices, skip, skip)
  }
  const samples = await readColours(options, request, timeoutMs)
  return colours(indices, samples.foreground, samples.background)
}

/** Call at startup with exclusive access to a paired foreground TTY. */
export function detectColours(options: ColourOptions = {}): Promise<TerminalColours> {
  return detect(options, 'both')
}

/** Ask only for background. Choose dark if neither a reply nor a usable hint is available. */
export async function hasDarkBackground(options: ColourOptions = {}): Promise<boolean> {
  return (await detect(options, 'background')).theme !== 'light'
}
