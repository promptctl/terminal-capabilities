// M09.5. Keep the widget observation independent of the installed decision.
import {chromium} from 'playwright-core'
import {createHash} from 'node:crypto'
import {deflateSync} from 'node:zlib'
import {readFileSync, writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {execFileSync} from 'node:child_process'

const path = file => fileURLToPath(new URL(file, import.meta.url))
const digest = file => createHash('sha256').update(readFileSync(path(file))).digest('hex')
const data = JSON.parse(execFileSync('uv', ['run', '--no-project', '--with', 'fonttools==4.69.1',
  'python', '-IB', path('faces.py')]))
Object.assign(data, {question: 'Q09.2', method: 'M09.5', utc: new Date().toISOString(), node: process.version,
  tools: Object.fromEntries(['faces.py', 'faces.mjs', 'package-lock.json'].map(f => [f, digest(f)])),
  engine: JSON.parse(readFileSync(path('node_modules/@xterm/xterm/package.json'))).version, errors: []})
const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  data.chrome = browser.version()
  const page = await browser.newPage({viewport: {width: 1000, height: 700}})
  page.on('pageerror', error => data.errors.push(error.name))
  await page.route('**/*', route => route.abort())
  await page.addStyleTag({path: path('node_modules/@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: path('node_modules/@xterm/xterm/lib/xterm.js')})
  await page.evaluate(() => {
    const t = window.term = new window.Terminal({cols: 16, rows: 9, fontSize: 20, allowProposedApi: true,
      theme: {foreground: '#fff', background: '#000'}})
    t.open(document.body)
  })
  for (const face of data.faces) {
    const observed = await page.evaluate(async ({full, family}) => {
      const font = new FontFace(family, 'local("' + full + '")')
      await font.load()
      document.fonts.add(font)
      const term = window.term
      term.options.fontFamily = '"' + family + '"'
      const write = data => new Promise(done => term.write(data, done))
      const advances = {}
      for (const c of ['x', '\u0378', 'س']) {
        await write('\r' + c)
        advances[c] = term.buffer.active.cursorX
      }
      const rows = ['CTRL:x\u0378\u0379xس', 'سس', 'س\u200cس', '\ufeb3\ufeb2', 'AאבZ']
      const mixed = '[Aب12سZ]'
      const frame = '\x1b[2J\x1b[H' + rows.join('\r\n') + '\x1b[6;13H' + mixed + '\x1b[9;1HEND'
      await write(new TextEncoder().encode(frame))
      await document.fonts.ready
      await new Promise(requestAnimationFrame)
      await new Promise(requestAnimationFrame)
      const lines = term.element.querySelector('.xterm-rows')
      const probe = document.createElement('div')
      probe.dir = 'ltr'
      probe.style.font = '20px ' + term.options.fontFamily
      probe.textContent = rows[4]
      document.body.appendChild(probe)
      function positions(parent) {
        const result = []
        const walker = document.createTreeWalker(parent, NodeFilter.SHOW_TEXT)
        for (let node; (node = walker.nextNode());) {
          const range = document.createRange()
          for (let i = 0; i < node.length; i++) {
            range.setStart(node, i)
            range.setEnd(node, i+1)
            result.push([node.data[i], range.getBoundingClientRect().left])
          }
        }
        return result
      }
      const visual = {widget: positions(lines.children[4]), reference: positions(probe)}
      probe.remove()
      const box = term.element.querySelector('.xterm-screen').getBoundingClientRect()
      const buffer = Array.from({length: term.rows}, (_, i) => {
        const line = term.buffer.active.getLine(i)
        return [line.translateToString(true), line.isWrapped]
      })
      return {rows, frame, mixed, advances, buffer, visual, grid: [term.cols, term.rows], loaded: font.status,
        configured: term.options.fontFamily, mounted: getComputedStyle(lines.children[0]).fontFamily,
        clip: {x: box.x, y: box.y, width: box.width, height: box.height}}
    }, face)
    const png = await page.screenshot({clip: observed.clip})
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
    observed.screen = {width: pixels.width, height: pixels.height, red: deflateSync(Buffer.from(pixels.red)).toString('base64')}
    observed.selections = await page.evaluate(() => {
      const t = window.term
      function select(x, y, length) {
        t.select(x, y, length)
        const sink = new DataTransfer()
        const event = new ClipboardEvent('copy', {clipboardData: sink, bubbles: true, cancelable: true})
        t.element.dispatchEvent(event)
        const observed = {selection: t.getSelection(), copied: sink.getData('text/plain'), handled: event.defaultPrevented}
        t.clearSelection()
        return observed
      }
      return {control: select(0, 0, 4), mixed: select(12, 5, 8), joined: select(0, 1, 2), separate: select(0, 2, 2)}
    })
    Object.assign(face, observed)
  }
  await page.evaluate(() => window.term.dispose())
  await page.close()
  data.closed = page.isClosed()
} finally { await browser.close() }
data.disconnected = !browser.isConnected()
writeFileSync(process.argv[2], JSON.stringify(data, null, 2) + '\n', {flag: 'wx'})
