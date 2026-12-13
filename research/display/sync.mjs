// M06.1 measures parser data events independently of display repaint.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import headless from '@xterm/headless'

const local = name => readFileSync(new URL(name, import.meta.url))
const mode = '\x1b[?2026$p'
const reset = '\x1b[?2026l'

async function observe(change, events) {
  const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  const start = process.hrtime.bigint()
  function log(kind, data) {
    events.push({ns: Number(process.hrtime.bigint() - start), kind, data})
  }
  // [LAW:no-ambient-temporal-coupling] Subscribe once. Closing depends only on parser completion.
  try {
    terminal.onData(data => log('data', data))
    for (const input of ['\x1b[7;13H', mode, change, mode, '\x1b[6n', reset, mode]) {
      log('write', input)
      await new Promise(done => terminal.write(input, done))
      log('complete')
    }
  } finally {
    terminal.dispose()
    log('disposed')
  }
}

const record = {
  method: 'M06.1', question: 'Q06.1', utc: new Date().toISOString(),
  recorder_sha256: createHash('sha256').update(local('sync.mjs')).digest('hex'),
  node: process.version, system: process.platform, release: release(), arch: process.arch,
  engine: JSON.parse(local('node_modules/@xterm/headless/package.json')).version,
  grid: [80, 24], baseline: [], update: [],
}
try {
  await observe(reset, record.baseline)
  await observe('\x1b[?2026h', record.update)
} catch (error) {
  record.failure = error.name
  throw error
} finally {
  console.log(JSON.stringify(record, null, 2))
}
