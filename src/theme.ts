import {readDefaults} from './defaults.js'
import type {SessionSnapshot} from './session.js'

export type ThemeSurface = Readonly<{
  responder: number
  reverse?: boolean | 'unknown'
  transparent?: boolean | 'unknown'
}>

// [LAW:domain-language] This policy names a light or dark background. It never certifies contrast.
export function channel(hex: string) {
  return parseInt(hex,16) / (16 ** hex.length - 1)
}

export function variant([r,g,b]: readonly [string,string,string]) {
  const brightness = 0.299 * channel(r) + 0.587 * channel(g) + 0.114 * channel(b)
  return brightness >= 0.5 ? 'light' as const : 'dark' as const
}

// [LAW:single-enforcer] The same observation determines the first frame and the only useful refinement.
export function readTheme(view: SessionSnapshot, {responder, reverse = false, transparent = false}: ThemeSurface) {
  if (!Number.isSafeInteger(responder) || responder < 0) throw new RangeError('Invalid theme responder')
  const defaults = readDefaults(view, responder)
  if (view.status !== 'attached') {
    return Object.freeze({defaults, variant: 'neutral', reason: 'inactive'} as const)
  }
  if (transparent !== false || typeof reverse !== 'boolean') {
    return Object.freeze({defaults, variant: 'neutral', reason: 'unresolved-background'} as const)
  }
  const channel = reverse ? 'foreground' : 'background'
  const sample = defaults[channel]
  if (sample.status === 'unknown') {
    const query = Object.freeze({kind: 'colour', selector: reverse ? 10 : 11} as const)
    return Object.freeze({defaults, variant: 'neutral', reason: sample.reason, query} as const)
  }
  return Object.freeze({defaults, variant: variant(sample.rgb), reason: channel} as const)
}
