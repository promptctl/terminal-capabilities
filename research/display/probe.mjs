// M05.1. Observe completed writes, including outputs which elicit no data.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import headless from '@xterm/headless'

const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
const requests = ['\x1b[>0q', '\x1b[c', '\x1b[?2004$p', '\x1b[?2026$p', '\x1b[?2027$p',
  '\x1b[?u', '\x1b]11;?\x07', '\x1bP+q544e\x1b\\', '\x1b[6n']
let reply = ''
terminal.onData(data => { reply += data })
async function write(input) {
  reply = ''
  const bytes = Buffer.from(input)
  await new Promise(done => terminal.write(bytes, done))
  return {request_hex: bytes.toString('hex'), reply_hex: Buffer.from(reply).toString('hex'),
    cursor: [terminal.buffer.active.cursorX, terminal.buffer.active.cursorY]}
}
const record = {
  method: 'M05.1', questions: ['Q05.1', 'Q09.1'], utc: new Date().toISOString(),
  recorder_sha256: createHash('sha256').update(readFileSync(new URL(import.meta.url))).digest('hex'),
  node: process.version, system: process.platform, release: release(), arch: process.arch,
  engine: JSON.parse(readFileSync(new URL('node_modules/@xterm/headless/package.json', import.meta.url))).version,
  unicode: terminal.unicode.activeVersion, grid: [terminal.cols, terminal.rows],
  probes: [], cursorControl: [], pasteMode: [], samples: [],
}
try {
  for (const query of requests) record.probes.push(await write(query))
  for (const input of ['A', requests[8]]) record.cursorControl.push(await write(input))
  for (const input of [requests[2], '\x1b[?2004h', requests[2], '\x1b[?2004l', requests[2]]) {
    record.pasteMode.push(await write(input))
  }
  for (const text of ['e\u0301', '中', '👩‍💻', '🇺🇸', '❤️']) {
    record.samples.push({text, origin: await write('\r\n'), result: await write(text)})
  }
} finally {
  terminal.dispose()
}
console.log(JSON.stringify(record, null, 2))
