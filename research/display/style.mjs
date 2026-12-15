// M03.1. One synthetic surface, independent cell, pixel and activation observations.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import {fileURLToPath} from 'node:url'
import {deflateSync} from 'node:zlib'
import {chromium} from 'playwright-core'
import {hyperlink, underline} from '../effects/style.mjs'

const file = path => fileURLToPath(new URL(path, import.meta.url))
const digest = path => createHash('sha256').update(readFileSync(file(path))).digest('hex')
const version = name => JSON.parse(readFileSync(file('node_modules/' + name + '/package.json'))).version
const label = 'PSSDDCC[there]END'
const decorated = 'P' + underline('single', 'SS') + underline('double', 'DD') +
  underline('curly', 'CC') + '[' + hyperlink('https://example.org/ref?q=b6#section', 'there') + ']END'
// [LAW:verifiable-goals] The direct control uses E08's known BEL form, independent of the renderer.
const phases = [
  ['DIRECT', 'PSSDDCC[\x1b]8;;https://example.org\x07there\x1b]8;;\x07]END'],
  ['WIPE1', ''], ['PLAIN', label], ['WIPE2', ''], ['EFFECT', decorated], ['WIPE3', '']
]

// [LAW:effects-at-boundaries] Decode Chrome's screenshot, never the widget's backing store.
async function capture(page, clip) {
  const png = await page.screenshot({clip})
  const {width, height, rgba} = await page.evaluate(async encoded => {
    const image = new Image()
    image.src = 'data:image/png;base64,' + encoded
    await image.decode()
    const canvas = document.createElement('canvas')
    canvas.width = image.width
    canvas.height = image.height
    const ctx = canvas.getContext('2d')
    ctx.drawImage(image, 0, 0)
    const pixels = ctx.getImageData(0, 0, image.width, image.height)
    return {width: image.width, height: image.height, rgba: [...pixels.data]}
  }, png.toString('base64'))
  return {width, height, rgba_zlib: deflateSync(Buffer.from(rgba)).toString('base64')}
}

async function observe(page, phase, row) {
  await page.mouse.move(0, 0)
  const start = performance.now()
  const frame = Buffer.from('\x1b[?25l\x1b[H\x1b[2J' + row + '\x1b[2;1H' + phase)
  const sample = await page.evaluate(async data => {
    const {term} = window
    // [LAW:no-ambient-temporal-coupling] Sample the completed write before any link hover.
    await new Promise(done => term.write(Uint8Array.from(data), done))
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
    const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
    const line = term.buffer.active.getLine(0)
    const text = line.translateToString(true)
    const cells = Array.from(text, (_, i) => {
      const cell = line.getCell(i)
      const id = cell.extended.urlId
      return [cell.getUnderlineStyle(), Boolean(cell.isInverse()),
        id ? term._core._oscLinkService.getLinkData(id).uri : null]
    })
    return {grid: [term.cols, term.rows], marker: term.buffer.active.getLine(1).translateToString(true),
      text, cells, x: rect.x, y: rect.y, dx: rect.width / term.cols, dy: rect.height / term.rows}
  }, [...frame])
  const {x, y, dx, dy} = sample
  const pixels = await capture(page, {x, y, width: dx * label.length, height: dy})
  // [LAW:no-ambient-temporal-coupling] M13.5b found cached targets after a same-line replacement.
  const via = [x + dx / 2, y + dy * 2.5]
  await page.mouse.move(...via)
  const clicks = []
  for (let column = label.indexOf('['); column < label.length; column++) {
    const point = [x + (column + 0.5) * dx, y + dy / 2]
    await page.mouse.move(...point)
    await page.evaluate(() => new Promise(requestAnimationFrame))
    await page.mouse.click(...point)
    clicks.push(await page.evaluate(() => window.targets.splice(0)))
  }
  return {...sample, via, frame: frame.toString('hex'), pixels, clicks, elapsed_ms: performance.now() - start}
}

const record = {
  method: 'M03.1', questions: ['Q02.1', 'Q03.1'], utc: new Date().toISOString(),
  recorder_sha256: digest('style.mjs'), encoder_sha256: digest('../effects/style.mjs'),
  lock_sha256: digest('package-lock.json'), node: process.version, platform: process.platform,
  release: release(), engine: version('@xterm/xterm'), playwright: version('playwright-core'),
  rows: [], errors: []
}
const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  record.chrome = browser.version()
  const page = await browser.newPage({viewport: {width: 800, height: 500}})
  page.on('pageerror', error => record.errors.push(error.name))
  await page.route('**/*', route => route.abort())
  await page.addStyleTag({path: file('node_modules/@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: file('node_modules/@xterm/xterm/lib/xterm.js')})
  await page.evaluate(() => {
    window.targets = []
    window.term = new window.Terminal({cols: 80, rows: 24, allowProposedApi: true,
      fontSize: 22, fontFamily: 'monospace', theme: {background: '#000', foreground: '#fff'},
      linkHandler: {activate: (_, target) => window.targets.push(target)}})
    window.term.open(document.body)
  })
  for (const [phase, row] of phases) record.rows.push(await observe(page, phase, row))
  await page.evaluate(() => window.term.dispose())
  record.pages = page.context().pages().map(tab => tab.url())
} finally {
  await browser.close()
  record.disconnected = !browser.isConnected()
}
console.log(JSON.stringify(record, null, 2))
