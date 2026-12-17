import {readFileSync, writeFileSync} from 'node:fs'
import {check} from 'terminal-capabilities'

const {previous, trials, entry} = JSON.parse(readFileSync(0, 'utf8'))
const old = await import(previous)

// [LAW:effects-at-boundaries] Only the CLI reads the host or writes presentation bytes.
function encode(action) {
  const codes = {rgb: ['38;2;94;135;175', '38;2;96;135;175'], indexed: ['38;5;67', '38;5;67'], basic: [34, 34]}
  if (action.kind === 'fallback') return action.text === 'plain' ? 'PRT.END\n' : ''
  const [r, t] = codes[action.encoding]
  return 'P\x1b[' + r + 'mR\x1b[' + t + 'mT\x1b[0m.END\n'
}

function first(decide) {
  const input = {output: process.stdout, env: {TERM: entry.term}, terminfo: entry}
  const start = process.hrtime.bigint()
  const answer = decide('colour', input)
  const ns = Number(process.hrtime.bigint() - start)
  return {ns, encoding: answer.action.encoding}
}

const cost = {previous: first(old.check), current: first(check)}
const rows = trials.map(({env, writers}) => writers.map(({bits, terminfo, detached, ...options}, i) => {
  const output = i ? process.stderr : process.stdout
  const scope = {target: i ? 'stderr' : 'stdout', recipient: 'fixture', generation: 1}
  const observations = bits.map(value => ({
    operation: 'colour', source: 'host', when: 'before', kind: 'depth', value: Math.abs(value),
    basis: 'unforced', scope: value < 0 ? {...scope, generation: 0} : detached ? {...scope, recipient: 'old'} : scope
  }))
  const effective = output.getColorDepth(env)
  observations.push({operation: 'colour', source: 'host', when: 'before', kind: 'depth',
    value: effective, basis: 'effective', scope})
  const answer = check('colour', {output, scope, observations, env, terminfo, ...options})
  output.write(encode(answer.action))
  return {tty: output.isTTY, target: scope.target, effective, inferred: answer.inferred, requested: answer.requested,
    depth: answer.depth, action: answer.action, reason: answer.reasons[0].rule}
}))
writeFileSync('result.json', JSON.stringify({cost, rows}))
