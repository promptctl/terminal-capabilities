import {fstatSync, readFileSync, writeFileSync} from 'node:fs'
import * as current from 'terminal-capabilities'

const {previous, trials} = JSON.parse(readFileSync(0, 'utf8'))
const baseline = await import(previous)
const writers = [process.stdout, process.stderr]
const rows = []
for (const trial of trials) {
  for (const [arm, api] of [['previous', baseline], ['withheld', current], ['current', current]]) {
    const stdin = api.inspectEndpoint({platform: 'windows', handle: 'stdin', direction: 'input',
      mode: {status: 'read', flags: trial.input}})
    for (const [i, stream] of writers.entries()) {
      const name = i ? 'stderr' : 'stdout'
      const {transport, mode} = trial.outputs[i]
      const start = process.hrtime.bigint()
      const {output} = api.inspectEndpoint({platform: 'windows', direction: 'output', handle: name,
        mode: arm === 'withheld' ? undefined : mode, transport})
      const view = api.snapshot({output, env: process.env})
      const {action} = view.check('colour')
      const ns = Number(process.hrtime.bigint() - start)
      const label = [trial.name, arm, name].join('/')
      const sgr = {basic: '34', indexed: '38;5;67', rgb: '38;2;94;135;175'}
      const bytes = action.kind === 'use' ? '\x1b[' + sgr[action.encoding] + 'mX\x1b[0m' : 'X'
      stream.write(label + '|' + bytes + '.\n')
      rows.push({label, input: stdin.vt, vt: view.vtOutput, action, ns})
    }
  }
}
writeFileSync('result.json', JSON.stringify({rows, pipes: [1, 2].map(fd => fstatSync(fd).isFIFO())}))
