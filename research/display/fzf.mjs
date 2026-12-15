// One fresh browser terminal per case. Only xterm.js encodes pastes and answers fzf.
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'
import {chromium} from 'playwright-core'

const local = path => fileURLToPath(new URL('node_modules/' + path, import.meta.url))
const version = name => JSON.parse(readFileSync(local(name + '/package.json'))).version
const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  const page = await browser.newPage()
  await page.route('**/*', route => route.abort())
  await page.addScriptTag({path: local('@xterm/xterm/lib/xterm.js')})
  console.log(JSON.stringify({
    chrome: browser.version(), node: process.version, playwright: version('playwright-core'),
    engine: version('@xterm/xterm'), headless: true,
  }))
  for await (const line of createInterface({input: process.stdin})) {
    const reply = await page.evaluate(async command => {
      if (command.start) {
        window.term?.dispose()
        document.body.replaceChildren()
        window.term = new window.Terminal({cols: 80, rows: 24})
        window.term.open(document.body)
        window.data = []
        window.term.onData(bytes => window.data.push(bytes))
      }
      const terminal = window.term
      // [LAW:no-ambient-temporal-coupling] Await the parser even on teardown.
      if (command.write) {
        await new Promise(done => terminal.write(new Uint8Array(command.write), done))
      }
      if (command.paste) {
        if (window.data.length) throw new Error('Unexpected data before paste')
        terminal.paste(command.paste)
        return {encoded: window.data.splice(0).join(''), grid: [terminal.cols, terminal.rows]}
      }
      const buffer = terminal.buffer.active
      // fzf 0.75 prints the same bar on every row. Keep the background
      // of the first cell so readers can distinguish the active candidate.
      const rows = []
      for (let i = 0; i < terminal.rows; i++) {
        const row = buffer.getLine(buffer.baseY + i)
        const text = row.translateToString(true).trim()
        const cell = row.getCell(0)
        if (text) rows.push({text, background: cell.isBgDefault() ? null : cell.getBgColor()})
      }
      return {rows, synchronized: terminal.modes.synchronizedOutputMode, replies: window.data.splice(0)}
    }, JSON.parse(line))
    console.log(JSON.stringify(reply))
  }
} finally {
  await browser.close()
}
