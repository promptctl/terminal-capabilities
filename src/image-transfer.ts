import type {FrameSize} from './audience.js'
import {textDecision} from './decision.js'
import type {Capture} from './evidence.js'
import type {Graphics} from './graphics.js'
import type {Preview} from './preview.js'

export type ImageCandidate = Readonly<{
  frames: readonly [FrameSize, ...FrameSize[]]
  /** Largest complete input string known to be accepted at the receiver. */
  receiverLimit: number | 'unknown'
} & (
  | {operation: 'image.sixel'; scrolling?: boolean}
  | {operation: 'image.kitty.inline'}
  | {operation: 'image.kitty.file' | 'image.kitty.shared'
      /** Facts for this exact reference at the current display. */
      namespace: 'shared' | 'local-only' | 'unknown'; grant: 'allow' | 'deny' | 'unknown'}
  | {operation: 'image.iterm.single'; sizing: 'cells' | 'pixels'}
  | {operation: 'image.iterm.multipart'; sizing: 'cells' | 'pixels'
      assembly: 'native' | Readonly<{bytes: number; decoderLimit: number | 'unknown'}>}
)>

function multipart(c: Extract<ImageCandidate, {operation: 'image.iterm.multipart'}>, graphics: Graphics) {
  const {assembly} = c
  if (assembly === 'native') return graphics.evidence.multipart.native ? undefined : 'image.native-multipart-unverified'
  const {bytes, decoderLimit} = assembly
  if (!Number.isSafeInteger(bytes) || bytes < 1 ||
      decoderLimit !== 'unknown' && (!Number.isSafeInteger(decoderLimit) || decoderLimit < 0)) {
    throw new TypeError('Invalid assembled image length')
  }
  if (decoderLimit === 'unknown') return 'image.decoder-limit-unknown'
  if (bytes > decoderLimit) return 'image.assembled-frame-too-large'
  return graphics.evidence.multipart.assembled ? undefined : 'image.host-assembly-unverified'
}

function preview(c: ImageCandidate, graphics: Graphics): Preview {
  const {operation, frames, receiverLimit: limit} = c
  const minimum = operation === 'image.iterm.multipart' ? 2 : 1
  const multiple = operation === 'image.iterm.multipart' || operation === 'image.kitty.inline'
  if (!Array.isArray(frames) || frames.length < minimum || !multiple && frames.length !== 1) {
    throw new TypeError('Expected complete image frames for the selected transfer')
  }
  const copy = ({bytes, escapes, containsST}: FrameSize) => Object.freeze({bytes, escapes, containsST})
  const framing = Object.freeze([copy(frames[0]), ...frames.slice(1).map(copy)] as const)
  const largestFrame = framing.reduce((largest, frame) => Math.max(largest, frame.bytes), 0)
  const base = {largestFrame, limit, framing}
  switch (operation) {
    case 'image.sixel': return {operation, ...base, ...(c.scrolling !== undefined && {scrolling:c.scrolling})}
    case 'image.kitty.inline': return {operation, ...base}
    case 'image.kitty.file':
    case 'image.kitty.shared': {
      if (!['shared', 'local-only', 'unknown'].includes(c.namespace) || !['allow', 'deny', 'unknown'].includes(c.grant)) {
        throw new TypeError('Invalid image reference facts')
      }
      const refusal = c.grant !== 'allow' ? 'image.reference-grant-required' :
        c.namespace !== 'shared' ? 'image.unresolved-medium' : undefined
      return {operation, ...base, resolved: !refusal, ...(refusal && {refusal})}
    }
    case 'image.iterm.single': return {operation, ...base, sizing: c.sizing}
    case 'image.iterm.multipart': {
      const refusal = multipart(c, graphics)
      return {operation, ...base, sizing: c.sizing, ...(refusal && {refusal})}
    }
  }
}

// [LAW:effects-at-boundaries] The encoder keeps ownership of references, bytes and writes.
export function selectTransfer(input: Capture, graphics: Graphics, candidates: readonly ImageCandidate[]) {
  if (input !== graphics.input) {
    const text = textDecision(input).advice.action
    const action = text.kind === 'reroute' ? {kind: 'skip', cause: text.cause} as const :
      {kind: 'text', cause: 'image.stale-capture'} as const
    return Object.freeze({candidates: Object.freeze([]), plan: Object.freeze({
      choices: Object.freeze([]), action: Object.freeze(action),
    })})
  }
  const options = candidates.map(c => preview(c, graphics))
  const plan = graphics.plan(options)
  const decisions = plan.choices.map(choice => Object.freeze({index: choice.index,
    ...(choice.failure === undefined && {preview: Object.freeze(options[choice.index])}),
    reasons: choice.required.find(required => !required.usable && choice.transfer.usable)?.reasons ?? choice.transfer.reasons,
    frames: choice.frames, recipe: choice.recipe,
  }))
  return Object.freeze({candidates: Object.freeze(decisions), plan})
}
