import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import headless from '@xterm/headless'

// [LAW:verifiable-goals] The recipient sees only bytes taken from the master side of the PTY.
async function observe(hex) {
  const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  const start = process.hrtime.bigint()
  try {
    await new Promise(done => terminal.write(Buffer.from(hex, 'hex'), done))
    const screen = terminal.buffer.active
    const rows = []
    for (let y = 0; y < terminal.rows; ++y) {
      const line = screen.getLine(y)
      const text = line.translateToString(true)
      if (!text) continue
      const foreground = Array.from(text, (_, x) => {
        const cell = line.getCell(x)
        return [cell.getFgColorMode(), cell.getFgColor()]
      })
      rows.push({y, text, foreground})
    }
    return {hex, rows, ns: Number(process.hrtime.bigint() - start)}
  } finally {
    terminal.dispose()
  }
}

const version = JSON.parse(readFileSync(new URL('node_modules/@xterm/headless/package.json', import.meta.url))).version
const results = []
for (const bytes of JSON.parse(readFileSync(0, 'utf8'))) results.push(await observe(bytes))
const engine = createHash('sha256').update(readFileSync(new URL(import.meta.resolve('@xterm/headless')))).digest('hex')
console.log(JSON.stringify({version, engine, results, disposed: true}))
