import {reason, type Reasons} from './evidence.js'
import type {Graphics} from './graphics.js'
import {kittyFeatures} from './operations.js'
import {placementGraphics, type PreviewPlan} from './viewer.js'

export type AnimationFeature = Exclude<typeof kittyFeatures[number],'image.kitty.delete'>
export type Animation = Readonly<{
  action: 'animate' | 'advanced' | 'static' | 'text' | 'skip'
  features?: Readonly<Record<AnimationFeature, ReturnType<Graphics['check']>>>
  reasons: Reasons<string>
  /** Advanced writes require the exact base placement's completed receipt. */
  current(): boolean
}>

function why(rule: string): Reasons<string> {
  return Object.freeze([reason(rule)])
}

// [LAW:effects-at-boundaries] Refine the issued viewer plan. The host owns resident frames, IDs and writes.
export function detectAnimation(placement: PreviewPlan, required: readonly AnimationFeature[]): Animation {
  const effects = kittyFeatures.filter(operation => operation !== 'image.kitty.delete')
  if (!Array.isArray(required) || !Array.from(required).every(operation => effects.includes(operation))) {
    throw new TypeError('Unknown image animation feature')
  }
  const requested = Array.from<AnimationFeature>(required)
  const bound = placement[placementGraphics]?.()
  if (!bound) return Object.freeze({action:'skip',reasons:why('image.placement-stale'),current:() => false})
  const {graphics,owns} = bound
  const features = Object.freeze(Object.fromEntries(effects.map(op => [op,graphics.check(op)])) as
    Record<AnimationFeature,ReturnType<Graphics['check']>>)
  const {action,transfer,reasons} = placement
  if (action.kind === 'text' || action.kind === 'skip') {
    return Object.freeze({action:action.kind,features,reasons,current:() => action.kind === 'text' && placement.current()})
  }
  const selected = transfer.plan.action
  const blocked = requested.find(op => !features[op].usable)
  if (selected.kind !== 'preview' || !selected.operation.startsWith('image.kitty.')) {
    return Object.freeze({action:'static',features,reasons:why('image.non-kitty-placement'),current:placement.current})
  }
  if (blocked || !requested.length) {
    return Object.freeze({action:'static',features,
      reasons:blocked ? features[blocked].reasons : why('image.no-advanced-request'),current:placement.current})
  }
  const motion = requested.includes('image.kitty.animation')
  return Object.freeze({action:motion ? 'animate' : 'advanced',features,
    reasons:why(motion ? 'image.playback-eligible' : 'image.advanced-eligible'),current:owns})
}

export type DetectAnimation = typeof detectAnimation
