import {snapshot} from 'terminal-capabilities'
import {diagnostic, draw} from './renderer.mjs'

// A pipeline with separate report and diagnostic channels. Use a common sink if they are joined.
const outputs = [
  {sink: 'report', view: snapshot({output: process.stdout, role: 'machine'})},
  {sink: 'diagnostic', view: snapshot({output: process.stderr, env: process.env})}
]
const streams = [process.stdout, process.stderr]
process.stdout.write(JSON.stringify({ok: false}) + '\n')
await draw(outputs, diagnostic, (index, bytes) => streams[index].write(bytes))
