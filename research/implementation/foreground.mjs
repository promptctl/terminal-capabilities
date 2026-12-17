import {readFileSync, writeFileSync} from 'node:fs'
import {inspectEndpoint, snapshot} from 'terminal-capabilities'

// [LAW:effects-at-boundaries] The caller owns the observed marker and its printable alternative.
const rows = []
for (const {name, facts, frame} of JSON.parse(readFileSync(0, 'utf8'))) {
  const start = process.hrtime.bigint()
  const host = inspectEndpoint({handle: 'stdout', direction: 'output', ...facts})
  const result = snapshot({...host, env: process.env})
  const decision = result.vtOutput
  const colour = result.check('colour').action
  const ns = Number(process.hrtime.bigint() - start)
  const bytes = decision.action === 'controls' && colour.kind === 'use' ? Buffer.from(frame, 'hex') : Buffer.from('READY')
  process.stdout.write(bytes)
  rows.push({name, facts, ns, length: bytes.length, decision, colour})
}
writeFileSync('decisions.json', JSON.stringify(rows))
