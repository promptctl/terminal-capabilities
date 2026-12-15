/** M08.5 · Render exactly what each M08.3 client received, including startup and redraws. */
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import {fileURLToPath} from 'node:url'
import {deflateSync} from 'node:zlib'
import {chromium} from 'playwright-core'

const file = name => fileURLToPath(new URL(name, import.meta.url))
const sha = data => createHash('sha256').update(data).digest('hex')
const version = name => JSON.parse(readFileSync(file('node_modules/' + name + '/package.json'))).version
const input = readFileSync(process.argv[2])
const source = JSON.parse(input)
const run = {question: 'Q08.1', method: 'M08.5', utc: new Date().toISOString(),
  source_sha256: sha(input), package: source.package, archive_sha256: source.sha256,
  recorder_sha256: sha(readFileSync(file('adopt-links.mjs'))), lock_sha256: sha(readFileSync(file('package-lock.json'))),
  node: process.version, system: process.platform, release: release(), arch: process.arch,
  engine: version('@xterm/xterm'), playwright: version('playwright-core'), samples: [], errors: []}

// [LAW:verifiable-goals] Sample the composited screenshot before introducing link hover.
async function channel(page, clip) {
  const png = await page.screenshot({clip})
  const red = await page.evaluate(async data => {
    const image = await createImageBitmap(new Blob([new Uint8Array(data)], {type: 'image/png'}))
    const {width, height} = image
    const canvas = new OffscreenCanvas(width, height).getContext('2d')
    canvas.drawImage(image, 0, 0)
    image.close()
    return [...canvas.getImageData(0, 0, width, height).data.filter((_, i) => i % 4 === 0)]
  }, [...png])
  return deflateSync(Buffer.from(red)).toString('base64')
}

async function observe(page, trial, client) {
  const bytes = Buffer.from(trial.observed[client].hex, 'hex')
  const started = performance.now()
  const result = {path: trial.kind, client, stream_sha256: sha(bytes), clicks: []}
  run.samples.push(result)
  await page.mouse.move(0, 0)
  const {x, y, dx, dy, scale} = await page.evaluate(async () => {
    document.body.replaceChildren()
    window.targets = []
    window.term = new Terminal({cols: 80, rows: 24, fontSize: 20, fontFamily: 'monospace',
      theme: {background: '#000', foreground: '#fff'},
      linkHandler: {activate: (_, uri) => targets.push(uri)}})
    term.open(document.body)
    await painted()
    const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
    return {x: rect.x, y: rect.y, dx: rect.width / term.cols, dy: rect.height / term.rows, scale: devicePixelRatio}
  })
  try {
    const clip = {x: Math.round(x + 3*dx), y, width: Math.round(x + 39*dx) - Math.round(x + 3*dx), height: 3*dy}
    result.layout = {x, y, dx, dy, scale, clip}
    result.blank = await channel(page, clip)
    result.grid = await page.evaluate(async data => {
      await new Promise(done => term.write(new Uint8Array(data), done))
      await painted()
      const buffer = term.buffer.active
      const text = Array.from({length: 4}, (_, i) => buffer.getLine(buffer.viewportY + i).translateToString(true))
      return {text, size: [term.cols, term.rows], mouse: term.modes.mouseTrackingMode}
    }, [...bytes])
    result.painted = await channel(page, clip)
    result.before_ms = performance.now() - started
    for (let row = 0; row < 3; row++) {
      // F31 observed cached link state on a reused row. Move off the sampled rows between groups.
      await page.mouse.move(x + dx, y + 5*dy)
      await page.evaluate(() => painted())
      for (let col = 3; col <= 9; col++) {
        const point = [x + (col + 0.5)*dx, y + (row + 0.5)*dy]
        await page.mouse.move(...point)
        await page.evaluate(() => painted())
        await page.mouse.click(...point)
        const hits = await page.evaluate(() => targets.splice(0))
        result.clicks.push({point, hits, ms: performance.now() - started})
      }
    }
  } finally {
    await page.evaluate(() => term.dispose())
    result.disposed = true
    result.elapsed_ms = performance.now() - started
  }
}

const browser = await chromium.launch({channel: 'chrome', headless: true})
try {
  run.chrome = browser.version()
  const page = await browser.newPage({viewport: {width: 1200, height: 760}, deviceScaleFactor: 1})
  await page.route('**/*', route => route.abort())
  page.on('pageerror', error => run.errors.push(error.name))
  await page.addStyleTag({path: file('node_modules/@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: file('node_modules/@xterm/xterm/lib/xterm.js')})
  await page.evaluate(() => {
    window.painted = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
  })
  for (const trial of source.trials) {
    if (trial.kind === 'direct' || (trial.kind === 'tmux' && trial.members.B)) {
      for (const client of Object.keys(trial.members)) await observe(page, trial, client)
    }
  }
  run.pages = page.context().pages().map(tab => tab.url())
} finally {
  await browser.close()
  run.disconnected = !browser.isConnected()
  console.log(JSON.stringify(run))
}
