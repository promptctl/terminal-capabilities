import {readFileSync} from 'node:fs'
import {snapshot, planSpan} from 'terminal-capabilities'

function gesture({column, callbacks}) {
  // Every recorded pointer coordinate used the first display row, including both quiet controls.
  return {row: 1, column, callbacks: callbacks.map(({row, start, end, provider, registration, uri, accepted, lastRow}) => {
    if (lastRow !== row) throw Error('Expected one row')
    return {provider, registration, uri, accepted, region: {row, start, end}}
  })}
}

function evaluate({engine, method, visits}) {
  return visits.map(({state, moved, stationary, before, prime, display}, i) => {
    const start = process.hrtime.bigint()
    const handle = method + '/' + i
    const scope = {target: 'output', generation: 1, recipient: handle}
    const [columns, rows] = display.grid
    const output = {endpoint: {platform: 'browser', direction: 'output', handle, widget: {columns, rows},
      handlers: {hyperlink: state.provider}}}
    const view = snapshot({output, scope, build: {product: 'xterm.js', version: engine}})
    const encoding = display.uris[1] ? 'osc8' : 'plain'
    const current = {...state, scope, encoding, row: 1, start: 2, end: 6}
    const decide = (subject, samples) => {
      const observed = {subject, gestures: samples.map(gesture)}
      const {activation, link} = planSpan(view, {activation: {current, observed}})
      return {activation, action: link.kind, text: link.text}
    }
    const sweep = decide(current, moved)
    const previous = before && {...current, frame: 1, provider: 'A', registration: 1,
      uri: 'https://example.org/one', label: before.rendered.slice(1,-1)}
    // [LAW:verifiable-goals] Retain the first dispatch even if the return sweep later succeeds.
    const early = stationary && decide(current, [stationary])
    const prior = before && decide(previous, [prime])
    return {handle, sweep, early, prior, elapsed: Number(process.hrtime.bigint()-start)}
  })
}
console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).flatMap(evaluate)))
