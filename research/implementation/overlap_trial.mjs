import {readFileSync} from 'node:fs'
import {assessActivation, snapshot} from 'terminal-capabilities'

const [chrome, ...desktop] = JSON.parse(readFileSync(0, 'utf8'))
const output = []
function check(surface, order, samples) {
  const {phase, row, column} = samples[0]
  const widget = phase === 'fresh' ? 2 : 1
  const scope = {target: order, recipient: surface, generation: widget}
  const view = snapshot({scope, output: {kind: 'browser'}})
  const linked = row === 1 || row === 3
  // [LAW:verifiable-goals] The expected recipient follows the registered operation, independent of who answered.
  const provider = linked ? 'osc' : order[1]
  const subject = {scope, frame: 1, label: 'there', start: 2, end: 6, row,
    registration: linked ? widget : samples[0].registration, provider,
    uri: linked ? 'https://example.org/osc' : 'action-'+provider, encoding: linked ? 'osc8' : 'plain'}
  const gestures = samples.map(({row, column, received}) => ({row, column, callbacks: received.map(hit => {
    if (hit.kind !== 'callback' || !Number.isInteger(hit.row)) throw Error('Unattributed callback')
    const {provider, registration, uri, start, end} = hit
    return {provider, registration, uri, accepted: true, region: {row: hit.row, start, end}}
  })}))
  const outcome = assessActivation(view, {current: subject, observed: {subject, gestures}})
  output.push({surface, order, phase, row, column, outcome})
}

for (const {actions, order, editor} of [...chrome.comparisons, ...desktop]) {
  const surface = editor ? 'desktop' : 'browser'
  // [LAW:domain-language] A file becoming active does not identify a VS Code built-in registration.
  for (const row of editor ? [2] : [1,2,3]) {
    const cells = actions.filter(a => a.row === row)
    for (const event of cells.filter(a => a.phase === 'stationary')) check(surface, order, [event])
    for (const phase of ['moved','fresh']) check(surface, order, cells.filter(a => a.phase === phase))
  }
}
console.log(JSON.stringify(output))
