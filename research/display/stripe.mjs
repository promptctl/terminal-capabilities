import {readFileSync} from 'node:fs'
import {deflateSync} from 'node:zlib'
import {fileURLToPath} from 'node:url'
import {chromium} from 'playwright-core'

const file = path => fileURLToPath(new URL('node_modules/' + path, import.meta.url))
const version = name => JSON.parse(readFileSync(file(name + '/package.json'))).version
const result = {engine: version('@xterm/xterm'), playwright: version('playwright-core'),
  node: process.version, errors: [], visits: []}
const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  result.chrome = browser.version()
  const page = await browser.newPage({viewport: {width: 1400, height: 850}})
  page.on('pageerror', error => result.errors.push(error.name))
  await page.route('**/*', route => route.abort())
  await page.addStyleTag({path: file('@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: file('@xterm/xterm/lib/xterm.js')})
  for (const frame of JSON.parse(readFileSync(0, 'utf8'))) {
    const start = performance.now()
    const view = await page.evaluate(async data => {
      document.body.replaceChildren()
      const term = window.term = new window.Terminal({cols: 80, rows: 24, allowProposedApi: true,
        fontSize: 22, fontFamily: 'monospace', cursorInactiveStyle: 'none',
        theme: {background: '#000', foreground: '#fff'}})
      term.open(document.body)
      window.draw = async bytes => {
        await new Promise(done => term.write(bytes, done))
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
      }
      await window.draw(Uint8Array.from(data))
      const line = term.buffer.active.getLine(term.buffer.active.viewportY)
      const text = line.translateToString(true)
      const cells = Array.from(text, (_, i) => {
        const c = line.getCell(i)
        const id = c.extended.urlId
        return [c.getUnderlineStyle(), !!c.isInverse(), c.getUnderlineColor(), c.isUnderlineColorRGB(),
          c.getFgColor(), id ? term._core._oscLinkService.getLinkData(id).uri : null]
      })
      const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
      return {text, cells, x: rect.x, y: rect.y, dx: rect.width / term.cols, dy: rect.height / term.rows}
    }, [...Buffer.from(frame, 'hex')])
    // [LAW:verifiable-goals] Decode the composited screenshot separately from the parser's stored attributes.
    const {x, y, dx, dy} = view
    const png = await page.screenshot({clip: {x, y, width: Math.max(view.text.length, 1)*dx, height: dy}})
    const {rgba, wipe} = await page.evaluate(async encoded => {
      const image = new Image()
      image.src = 'data:image/png;base64,' + encoded
      await image.decode()
      const canvas = document.createElement('canvas')
      canvas.width = image.width
      canvas.height = image.height
      const ctx = canvas.getContext('2d')
      ctx.drawImage(image, 0, 0)
      const pixels = ctx.getImageData(0, 0, image.width, image.height)
      await window.draw('\x1b[0m\x1b[H\x1b[2J')
      const wipe = window.term.buffer.active.getLine(window.term.buffer.active.viewportY).translateToString(true)
      window.term.dispose()
      return {rgba: [...pixels.data], wipe}
    }, png.toString('base64'))
    result.visits.push({...view, wipe, frame, pixels: deflateSync(Buffer.from(rgba)).toString('base64'),
      ms: performance.now() - start})
  }
  result.pages = page.context().pages().map(p => p.url())
} finally {
  await browser.close()
  result.closed = !browser.isConnected()
}
console.log(JSON.stringify(result))
