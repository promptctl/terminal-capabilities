import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'

// [LAW:verifiable-goals] Extract whole received streams. Preserve a portable subset of the field run.
const revision = '0620b05dee5efc16f881b160009d8c42885ffd58'
const file = 'research/evidence/E15.json'
const bytes = execFileSync('git', ['show', revision + ':' + file])
const {cases, versions, method, question} = JSON.parse(bytes)
const split = Object.entries(cases).filter(([key]) => key.startsWith('split/'))
const pairs = split.map(([key, {request, sinks, exit}]) => ({
  key, request, exit, stdout: sinks.stdout.utf8, stderr: sinks.stderr.utf8
}))
console.log(JSON.stringify({revision, file, sha256: createHash('sha256').update(bytes).digest('hex'),
  method, question, versions, pairs}, null, 2))
