const encodings = ['legacy', 'modifyOtherKeys', 'csi-u', 'kitty-events'] as const
const phases = ['press', 'repeat', 'release'] as const
export type KeyEventEncoding = typeof encodings[number]
export type KeyEventPhase = typeof phases[number]
export type KeyEventSource = 'physical' | 'synthetic' | 'injected'

export type KeyEventScope = Readonly<{
  provider: string
  version: string
  route: 'direct' | 'pane'
  screen: string
  attachmentGeneration: string
}>

export type KeyEventObservation = Readonly<{
  scope: KeyEventScope
  encoding: KeyEventEncoding
  key: string
  phase: KeyEventPhase
  source: KeyEventSource
  wireReceived: boolean
  dispatched: boolean
}>

export type KeyEventSelection = Readonly<{
  kind: 'observed' | 'fallback'
  encoding: KeyEventEncoding
  source: KeyEventSource | 'fallback'
  outcome: 'delivered' | 'no-host-bytes' | 'wire-only' | 'unmeasured' | 'conflicted'
  tried: readonly KeyEventEncoding[]
}>

export type KeyEventStrategyOptions = Readonly<{
  scope: KeyEventScope
  observations: readonly KeyEventObservation[]
  preference: readonly KeyEventEncoding[]
  fallback: 'legacy'
}>

export function sameScope(a: KeyEventScope, b: KeyEventScope) {
  return a.provider === b.provider && a.version === b.version && a.route === b.route &&
    a.screen === b.screen && a.attachmentGeneration === b.attachmentGeneration
}

// [LAW:parse-dont-validate] Two absent identities cannot establish the same keyboard.
export function copyScope({provider, version, route, screen, attachmentGeneration}: KeyEventScope): KeyEventScope {
  if (![provider, version, screen, attachmentGeneration].every(value => typeof value === 'string' && value.length) ||
      (route !== 'direct' && route !== 'pane')) throw new TypeError('Invalid keyboard scope')
  return Object.freeze({provider, version, route, screen, attachmentGeneration})
}

export function keyEventStrategy(options: KeyEventStrategyOptions) {
  const scope = copyScope(options.scope)
  const fallback = options.fallback
  const preference = [...new Set(options.preference)]
  if (fallback !== 'legacy' || !preference.every(encoding => encodings.includes(encoding))) {
    throw new TypeError('Invalid keyboard encoding')
  }
  const observations = options.observations.map(row => {
    const {encoding, key, phase, source, wireReceived, dispatched} = row
    if (typeof wireReceived !== 'boolean' || typeof dispatched !== 'boolean' ||
        !encodings.includes(encoding) || !phases.includes(phase) || typeof key !== 'string' || !key ||
        !['physical', 'synthetic', 'injected'].includes(source)) throw new TypeError('Invalid key measurement')
    return Object.freeze({scope: copyScope(row.scope), encoding, key, phase, source, wireReceived, dispatched})
  })

  function choose(key: string, phase: KeyEventPhase): KeyEventSelection {
    const matching = observations.filter(row => sameScope(row.scope, scope) && row.key === key && row.phase === phase)
    const tried: KeyEventEncoding[] = []
    let failure: KeyEventSelection['outcome'] = 'unmeasured'
    for (const encoding of preference) {
      const rows = matching.filter(value => value.encoding === encoding && value.source !== 'injected')
      if (!rows.length) continue
      tried.push(encoding)
      const delivered = rows.filter(value => value.wireReceived && value.dispatched)
      const missed = rows.some(value => !value.wireReceived || !value.dispatched)
      if (delivered.length && missed) {
        failure = 'conflicted'
        break
      }
      if (delivered.length) {
        return Object.freeze({kind: 'observed', encoding,
          source: delivered.some(value => value.source === 'physical') ? 'physical' : 'synthetic',
          outcome: 'delivered', tried: Object.freeze([...tried])})
      }
      if (rows.some(value => value.wireReceived) || failure === 'wire-only') failure = 'wire-only'
      else failure = 'no-host-bytes'
    }
    return Object.freeze({kind: 'fallback', encoding: fallback, source: 'fallback', outcome: failure,
      tried: Object.freeze([...tried])})
  }

  return Object.freeze({scope, choose})
}
