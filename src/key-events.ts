export type KeyEventEncoding = 'legacy' | 'modifyOtherKeys' | 'csi-u' | 'kitty-events'
export type KeyEventPhase = 'press' | 'repeat' | 'release'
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

function sameScope(a: KeyEventScope, b: KeyEventScope) {
  return a.provider === b.provider && a.version === b.version && a.route === b.route &&
    a.screen === b.screen && a.attachmentGeneration === b.attachmentGeneration
}

// [LAW:immutable-input] Copy the caller's scoped measurements into this replaceable strategy.
export function keyEventStrategy(options: KeyEventStrategyOptions) {
  const scope = Object.freeze({...options.scope})
  const fallback = options.fallback
  const observations = options.observations.map(row => {
    if (typeof row.wireReceived !== 'boolean' || typeof row.dispatched !== 'boolean' ||
        !['physical', 'synthetic', 'injected'].includes(row.source)) throw new TypeError('Invalid key measurement')
    return Object.freeze({
    scope: Object.freeze({...row.scope}), encoding: row.encoding, key: row.key, phase: row.phase,
    source: row.source, wireReceived: row.wireReceived, dispatched: row.dispatched
    })
  })
  const preference = [...new Set(options.preference)]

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
