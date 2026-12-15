/** M16.4b · Round-trip each writer frame through an isolated browser widget. */
import {chromium} from 'playwright-core'
import {createHash} from 'node:crypto'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'

const file = name => fileURLToPath(new URL(name, import.meta.url))
const digest = name => createHash('sha256').update(readFileSync(file(name))).digest('hex')
const version = name => JSON.parse(readFileSync(file('node_modules/' + name + '/package.json'))).version
const record = {question: 'Q16.1', method: 'M16.4b', utc: new Date().toISOString(), node: process.version,
  system: process.platform, release: release(), arch: process.arch, engine: version('@xterm/xterm'),
  playwright: version('playwright-core'), digests: Object.fromEntries(
    ['geometry.mjs', 'geometry.py', 'package-lock.json'].map(name => [name, digest(name)])), steps: [], errors: []}

async function relay(page) {
  const child = spawn('python3', ['-IB', file('geometry.py')], {stdio: ['pipe', 'pipe', 'inherit']})
  const exit = once(child, 'close')
  const lines = createInterface({input: child.stdout})[Symbol.asyncIterator]()
  const exchange = async event => {
    if (event) child.stdin.write(JSON.stringify(event) + '\n')
    const {value, done} = await lines.next()
    if (done) throw new Error('PTY child ended early')
    return JSON.parse(value)
  }
  try {
    record.session = await exchange()
    for (const [grid, forward] of [[[64, 16], true], [[80, 21], false], [[80, 21], true]]) {
      await page.evaluate(async grid => {
        term.resize(...grid)
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
      }, grid)
      const sent = await exchange({grid, forward})
      const widget = await page.evaluate(async bytes => {
        const answers = []
        const listener = term.onData(data => answers.push(data))
        await new Promise(done => term.write(new Uint8Array(bytes), done))
        listener.dispose()
        const {width, height} = document.querySelector('.xterm-screen').getBoundingClientRect()
        const rows = Array.from({length: term.rows}, (_, i) => term.buffer.active.getLine(i).translateToString(true))
        return {grid: [term.cols, term.rows], css: [width, height], scale: devicePixelRatio, rows, answers}
      }, [...Buffer.from(sent.delivered, 'hex')])
      widget.answers = widget.answers.map(data => Buffer.from(data).toString('hex'))
      const received = await exchange({reply: widget.answers.join('')})
      record.steps.push({grid, forward, sent, widget, received})
    }
    child.stdin.end()
    record.cleanup = await exchange()
    record.exit = (await exit)[0]
  } finally {
    if (child.exitCode === null) child.stdin.end()
    await exit
  }
}

const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  record.chrome = browser.version()
  const page = await browser.newPage({viewport: {width: 960, height: 600}, deviceScaleFactor: 1})
  await page.route('**/*', route => route.abort())
  page.on('pageerror', error => record.errors.push(error.name))
  await page.addStyleTag({path: file('node_modules/@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: file('node_modules/@xterm/xterm/lib/xterm.js')})
  record.options = await page.evaluate(() => {
    window.term = new Terminal({cols: 64, rows: 16, fontSize: 16, windowOptions: {
      getWinSizePixels: true, getCellSizePixels: true, getWinSizeChars: true
    }})
    term.open(document.body)
    return term.options.windowOptions
  })
  try {
    await relay(page)
  } finally {
    await page.evaluate(() => term.dispose())
    record.disposed = true
  }
} finally {
  await browser.close()
  record.disconnected = !browser.isConnected()
  console.log(JSON.stringify(record))
}
