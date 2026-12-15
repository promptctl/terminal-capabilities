// M09.1 · Measure xterm.js cursor advance without inferring glyph appearance.
import {createHash} from 'node:crypto'
import {readFileSync, writeFileSync} from 'node:fs'
import {arch, platform, release} from 'node:os'
import {resolve} from 'node:path'
import headless from '@xterm/headless'

const TEXTS = [
  ['ascii', 'x'], ['combining', 'e\u0301'], ['middle_dot', '·'], ['wide', '中'],
  ['heart_text', '❤\ufe0e'], ['heart_emoji', '❤\ufe0f'], ['flag', '🇺🇸'], ['zwj', '👩‍💻'],
]
const hex = bytes => Buffer.from(bytes).toString('hex')
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
let reply = Buffer.alloc(0)
terminal.onData(data => { reply = Buffer.concat([reply, Buffer.from(data)]) })
async function write(bytes) {
  reply = Buffer.alloc(0)
  await new Promise(done => terminal.write(bytes, done))
  return {sent_hex: hex(bytes), reply_hex: hex(reply), cursor: [terminal.buffer.active.cursorX, terminal.buffer.active.cursorY]}
}
const enc = text => Buffer.from(text, 'utf8')
const cpr = '\x1b[6n'
const record = {evidence: 'E56b', question: 'Q09.1', method: 'M09.1', utc: new Date().toISOString(),
  node: process.version, system: platform(), release: release(), arch: arch(), engine: 'xterm-headless',
  engine_version: JSON.parse(readFileSync(new URL('node_modules/@xterm/headless/package.json', import.meta.url))).version,
  unicode_version: terminal.unicode.activeVersion, grid: [terminal.cols, terminal.rows],
  recorder_sha256: digest(readFileSync(new URL(import.meta.url))),
  lock_sha256: digest(readFileSync(new URL('package-lock.json', import.meta.url))),
  control_initial: null, decrqm_2027: null, samples: [], control_final: null, cleanup: null}
try {
  record.control_initial = await write(enc('\x1b[3;7H' + cpr))
  record.decrqm_2027 = await write(enc('\x1b[?2027$p'))
  for (const [name, text] of TEXTS) for (const column of [1, 80]) {
    const start = `\x1b[5;${column}H`
    const probe = enc(start + text + cpr)
    const measured = await write(probe)
    const next = await write(enc('Y' + cpr))
    record.samples.push({name, text, utf8_hex: hex(enc(text)), row: 5, column, ...measured,
      next_sent_hex: next.sent_hex, next_reply_hex: next.reply_hex, next_cursor: next.cursor})
  }
  record.control_final = await write(enc('\x1b[3;7H' + cpr))
} finally {
  terminal.dispose()
  record.cleanup = {terminal_disposed: true}
}
const destination = resolve(process.argv[2] ?? 'research/evidence/E56b.json')
writeFileSync(destination, JSON.stringify(record, null, 2) + '\n', {flag: 'wx'})
process.stdout.write(JSON.stringify({evidence: record.evidence, destination, samples: record.samples.length}) + '\n')
