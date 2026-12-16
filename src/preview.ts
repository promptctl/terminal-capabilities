import {textDecision, effect} from './decision.js'
import type {Capture, Operation} from './evidence.js'
import {kittyFeatures, previews} from './operations.js'

type Medium = 'image.kitty.file' | 'image.kitty.shared'
type Kitty = Readonly<{requires?: readonly (typeof kittyFeatures[number])[]}>

export type Preview = Readonly<(
  {operation: 'image.sixel'; scrolling?: boolean} |
  ({operation: 'image.kitty.inline'} & Kitty) |
  ({operation: Medium; resolved: boolean} & Kitty) |
  {operation: 'image.iterm.single' | 'image.iterm.multipart'; sizing: 'cells' | 'pixels'}
) & {
  largestFrame: number
  limit: number | 'unknown'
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

// [LAW:effects-at-boundaries] E73d and E74. No paths, download intent or encoded bytes enter the plan.
export function planPreview(input: Capture, candidates: readonly Preview[]) {
  const choices = Object.freeze(candidates.map((option, index) => {
    const {operation, largestFrame, limit} = option
    if (!previews.includes(operation) || !Number.isSafeInteger(largestFrame) || largestFrame < 1 ||
        (limit !== 'unknown' && (!Number.isSafeInteger(limit) || limit < 0))) throw new TypeError('Invalid preview')
    const block = limit === 'unknown' ? 'image.limit-unknown' : largestFrame > limit ? 'image.frame-too-large' :
      (option.operation === 'image.kitty.file' || option.operation === 'image.kitty.shared') &&
      option.resolved !== true ? 'image.unresolved-medium' : undefined
    const transfer = effect(input, operation, {block, grant: 'image.grant-required'})
    const required = Object.freeze(constraints(option).map(op => effect(input, op)))
    const failed = [transfer, ...required].find(step => !step.usable)
    return Object.freeze({index, operation, transfer, required, failure: failed?.reasons[0].rule})
  }))
  const best = choices.find(choice => !choice.failure)
  const text = textDecision(input).advice.action
  const action = best ? Object.freeze({kind: 'preview', operation: best.operation, index: best.index} as const) :
    text.kind === 'reroute' ? Object.freeze({kind: 'skip', cause: text.cause} as const) :
    Object.freeze({kind: 'text', cause: choices[0]?.failure ?? 'image.no-candidate'} as const)
  return Object.freeze({choices, action})
}
