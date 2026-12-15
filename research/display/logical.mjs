/** M09.2. Record only the synthetic widget, with a private copy-event sink. */
import {chromium} from 'playwright-core'
import {createHash} from 'node:crypto'
import {deflateSync} from 'node:zlib'
import {readFileSync, writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {execFileSync} from 'node:child_process'

const file = name => fileURLToPath(new URL(name, import.meta.url))
const digest = name => createHash('sha256').update(readFileSync(file(name))).digest('hex')
const data = JSON.parse(execFileSync('uv', ['run', '--no-project', '--with', 'fonttools==4.69.1',
  'python', '-IB', file('logical.py')]))
Object.assign(data, {node: process.version, browser_tool: digest('logical.mjs'),
  lock: digest('package-lock.json'), engine: JSON.parse(readFileSync(file('node_modules/@xterm/xterm/package.json'))).version})
const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  data.chrome = browser.version()
  for (const row of Object.values(data.runs)) {
    const page = await browser.newPage({viewport: {width: 1250, height: 720}})
    row.errors = []
    page.on('pageerror', e => row.errors.push(e.name))
    await page.route('**/*', route => route.abort())
    await page.addStyleTag({path: file('node_modules/@xterm/xterm/css/xterm.css')})
    await page.addScriptTag({path: file('node_modules/@xterm/xterm/lib/xterm.js')})
    const clip = await page.evaluate(async bytes => {
      const term = window.term = new window.Terminal({cols: 80, rows: 24, allowProposedApi: true,
        fontFamily: 'Menlo', fontSize: 20, theme: {foreground: '#fff', background: '#000'}})
      term.open(document.body)
      await new Promise(done => term.write(Uint8Array.from(bytes), done))
      await document.fonts.ready
      await new Promise(requestAnimationFrame)
      await new Promise(requestAnimationFrame)
      const rect = term.element.querySelector('.xterm-screen').getBoundingClientRect()
      return {x: rect.x, y: rect.y, width: rect.width * 12 / 80, height: rect.height * 4 / 24}
    }, [...Buffer.from(row.frame_hex, 'hex')])
    const png = await page.screenshot({clip})
    const pixels = await page.evaluate(async src => {
      const image = new Image()
      image.src = 'data:image/png;base64,' + src
      await image.decode()
      const {width, height} = image
      const canvas = Object.assign(document.createElement('canvas'), {width, height})
      const ctx = canvas.getContext('2d')
      ctx.drawImage(image, 0, 0)
      const rgba = ctx.getImageData(0, 0, width, height).data
      return {width, height, red: Array.from(rgba).filter((_, i) => i % 4 === 0)}
    }, png.toString('base64'))
    row.screen = {width: pixels.width, height: pixels.height, red: deflateSync(Buffer.from(pixels.red)).toString('base64')}
    const observed = await page.evaluate(() => {
      const t = window.term
      function select(x, y, length) {
        t.select(x, y, length)
        const sink = new DataTransfer()
        const event = new ClipboardEvent('copy', {clipboardData: sink, bubbles: true, cancelable: true})
        t.element.dispatchEvent(event)
        return {selection: t.getSelection(), copied: sink.getData('text/plain'), handled: event.defaultPrevented}
      }
      const rows = Array.from({length: 8}, (_, i) => {
        const line = t.buffer.active.getLine(i)
        return [line.translateToString(true), line.isWrapped]
      })
      const result = {rows, control: select(0, 0, 4), mixed: select(76, 4, 8)}
      t.dispose()
      return result
    })
    Object.assign(row, observed)
    await page.close()
    row.closed = page.isClosed()
  }
} finally {
  await browser.close()
}
data.disconnected = !browser.isConnected()
writeFileSync(process.argv[2], JSON.stringify(data, null, 2) + '\n', {flag: 'wx'})
