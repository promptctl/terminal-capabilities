import {writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const clock = process.hrtime.bigint
const start = clock()
const {check, snapshot} = await import('terminal-capabilities')
const imported = clock()
const report = {importNs: Number(imported - start), iterations: 1000, writers: []}
const url = 'https://example.org/study'
const labelWithUrl = '[there] ' + url
const linkedLabel = '[\x1b]8;;' + url + '\x1b\\there\x1b]8;;\x1b\\] ' + url

for (const output of [process.stdout, process.stderr]) {
  const target = {output, env: process.env}
  const before = clock()
  const link = check('hyperlink', target)
  const firstNs = Number(clock() - before)
  const held = snapshot(target)
  assert.deepEqual(held.check('hyperlink'), link)
  const warm = clock()
  let used = 0
  for (let i = 0; i < report.iterations; i++) used += Number(held.check('hyperlink').action.kind === 'use')
  const repeatedNs = Number(clock() - warm)
  assert.equal(used, link.action.kind === 'use' ? report.iterations : 0)
  const text = link.action.kind === 'use' ? linkedLabel : labelWithUrl
  output.write(text)
  report.writers.push({tty: output.isTTY === true, link, firstNs, repeatedNs})
}
writeFileSync(process.argv[2], JSON.stringify(report))
