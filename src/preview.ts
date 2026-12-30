import {measureEnvelope, type FrameSize} from './audience.js'
import {tracePath, type Forwarder} from './routes.js'
import {textDecision, effect} from './decision.js'
import type {Capture, Operation} from './evidence.js'
import {kittyFeatures, previews} from './operations.js'

type Medium = 'image.kitty.file' | 'image.kitty.shared'
type Kitty = Readonly<{requires?: readonly (typeof kittyFeatures[number])[]}>

// [LAW:single-enforcer] Every preview and replay uses the same media and placeholder policy.
export function imageEffect(input: Capture, operation: Operation, options: Parameters<typeof effect>[2] = {}) {
  let block = options.block
  if (!block && operation === 'image.kitty.placeholders') {
    const text = textDecision(input)
    const indexed = effect(input,'colour.indexed')
    const altersId = input.formatter.colour && input.formatter.colour !== 'preserve'
    if (!text.usable || text.delivery.outcome !== 'delivered' ||
        altersId || indexed.blocked || indexed.delivery.outcome !== 'delivered') {
      block = 'image.placeholder-id-path'
    }
  }
  const grant = previews.some(transfer => transfer === operation) || operation === 'image.kitty.frames' ||
    operation === 'image.kitty.placeholders'
  return effect(input,operation,{...options,block,...(grant && {grant:'image.grant-required'})})
}

export type Preview = Readonly<(
  {operation: 'image.sixel'; scrolling?: boolean} |
  ({operation: 'image.kitty.inline'} & Kitty) |
  ({operation: Medium; resolved: boolean} & Kitty) |
  {operation: 'image.iterm.single' | 'image.iterm.multipart'; sizing: 'cells' | 'pixels'}
) & {
  largestFrame: number
  limit: number | 'unknown'
  /** Complete strings before forwarding. Required when the path wraps frames. */
  framing?: readonly [FrameSize, ...FrameSize[]]
  /** A receiver-stage refusal supplied by an adapter. */
  refusal?: 'image.decoder-limit-unknown' | 'image.assembled-frame-too-large' | 'image.native-multipart-unverified'
    | 'image.host-assembly-unverified' | 'image.reference-grant-required' | 'image.unresolved-medium'
}>

// [LAW:domain-language] The caller measures the largest complete string at the limiting hop.
function constraints(option: Preview): Operation[] {
  switch (option.operation) {
    case 'image.sixel': return option.scrolling ? ['image.sixel.scroll'] : []
    case 'image.iterm.single':
    case 'image.iterm.multipart':
      if (option.sizing === 'cells') return ['image.iterm.cells']
      if (option.sizing === 'pixels') return ['image.iterm.pixels']
      throw new TypeError('Unknown inline sizing')
    default: {
      const extra = option.requires ?? []
      if (!extra.every(op => kittyFeatures.includes(op))) throw new TypeError('Unknown Kitty operation')
      return ['image.kitty.place', ...extra]
    }
  }
}

// [LAW:one-source-of-truth] D9.1 counts escaping and framing, including nested tmux.
function measureFrames(input: Capture, option: Preview) {
  const {steps} = tracePath(input, option.operation)
  const {path} = input
  const wrappers: (Forwarder | 'unknown')[] = []
  const relays: {at: number; limit: number | undefined}[] = []
  let refusal: string | undefined
  for (const step of steps) {
    if (step.source === 'endpoint') break
    const hop = typeof path === 'object' && 'hops' in path ? path.hops[step.at] : undefined
    if (step.kind === 'wrapped') {
      // A native image operation before a wrapper does not establish DCS transparency.
      if (step.at !== wrappers.length) refusal = 'image.wrapper-composition-unknown'
      wrappers.push(hop?.kind === 'layer' ? hop.forward ?? 'unknown' : 'unknown')
    } else if (step.kind === 'native') {
      relays.push({at: step.at, limit: hop?.kind === 'layer' ? hop.imageLimit : undefined})
    }
  }
  if (!option.framing) return {refusal: wrappers.length ? 'image.framing-required' : undefined}
  if (!option.framing.length) throw new TypeError('Empty image framing')
  if (refusal) return {refusal}
  const frames = Object.freeze(Array.from(option.framing, (frame, index) => {
    const envelope = measureEnvelope(frame, wrappers)
    const relay = relays.find(({limit}) => limit === undefined || frame.bytes > limit)
    const failure = envelope.reason !== 'open' ? envelope.reason
      : relay ? relay.limit === undefined ? 'image.relay-limit-unknown' : 'image.relay-frame-too-large'
      : option.limit === 'unknown' ? 'image.limit-unknown'
      : frame.bytes > option.limit ? 'image.frame-too-large' : undefined
    return Object.freeze({index, bytes: frame.bytes, envelope, ...(failure && {
      failure, at: envelope.reason !== 'open' ? envelope.at : relay?.at,
    })})
  }))
  const recipe = Object.freeze(wrappers.flatMap((layer, at) => layer === 'unknown' ? [] :
    [Object.freeze({at, kind: layer.kind})]).reverse())
  return {frames, recipe, refusal: frames.find(frame => frame.failure)?.failure}
}

// [LAW:effects-at-boundaries] E73d and E74. No paths, download intent or encoded bytes enter the plan.
export function planPreview(input: Capture, candidates: readonly Preview[]) {
  const choices = Object.freeze(candidates.map((option, index) => {
    const {operation, largestFrame, limit} = option
    if (!previews.includes(operation) || !Number.isSafeInteger(largestFrame) || largestFrame < 1 ||
        (limit !== 'unknown' && (!Number.isSafeInteger(limit) || limit < 0))) throw new TypeError('Invalid preview')
    const {frames, recipe, refusal} = measureFrames(input, option)
    const block = option.refusal ?? refusal ?? (limit === 'unknown' ? 'image.limit-unknown' : largestFrame > limit ? 'image.frame-too-large' :
      (option.operation === 'image.kitty.file' || option.operation === 'image.kitty.shared') &&
      option.resolved !== true ? 'image.unresolved-medium' : undefined)
    const transfer = imageEffect(input, operation, {block})
    const required = Object.freeze(constraints(option).map((op, index) => imageEffect(input, op,
      index === 0 && option.framing && transfer.usable ? {packet:transfer.delivery} : {})))
    const failed = [transfer, ...required].find(step => !step.usable)
    return Object.freeze({index, operation, transfer, required, failure: failed?.reasons[0].rule, ...(frames && {frames}), ...(recipe && {recipe})})
  }))
  const best = choices.find(choice => !choice.failure)
  const text = textDecision(input).advice.action
  const action = best ? Object.freeze({kind: 'preview', operation: best.operation, index: best.index} as const) :
    text.kind === 'reroute' ? Object.freeze({kind: 'skip', cause: text.cause} as const) :
    Object.freeze({kind: 'text', cause: choices[0]?.failure ?? 'image.no-candidate'} as const)
  return Object.freeze({choices, action})
}
