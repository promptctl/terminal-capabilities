import {spawn, execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {setTimeout as delay} from 'node:timers/promises'
import {chromium} from 'playwright-core'
import {digest} from '../../foundations/chrome.mjs'

const app = '/Applications/Visual Studio Code.app/Contents'
const local = name => fileURLToPath(new URL(name, import.meta.url))
const python = execFileSync('python3', ['-IBc', 'import sys;print(sys.executable)'], {encoding: 'utf8'}).trim()
const order = process.argv[2]
if (!['AB','BA'].includes(order)) throw new Error('Specify provider order AB or BA')
const root = mkdtempSync('/tmp/tc-editor-')
const profile = root + '/data'
const extension = root + '/fixture'
const write = (name, data = '') => writeFileSync(root + '/' + name, data)
const read = name => JSON.parse(readFileSync(root + '/' + name + '.json'))
const host = () => read('report')
const child = () => read('sample')
const product = JSON.parse(readFileSync(app + '/Resources/app/product.json'))
const result = {
  question: 'Q13.1', method: 'M13.7b', order, utc: new Date().toISOString(), node: process.version,
  os: execFileSync('sw_vers', ['-buildVersion'], {encoding: 'utf8'}).trim(), arch: process.arch,
  build: product.commit, python: execFileSync(python, ['-V'], {encoding: 'utf8'}).trim(),
  digests: Object.fromEntries(['child.py', 'extension.cjs', 'collect.mjs'].map(key => [key, digest(local(key))])),
  actions: []
}
const start = performance.now()
const step = name => { result.stage = name }
async function until(name, check, timeout = 12000) {
  step(name)
  const end = performance.now() + timeout
  while (performance.now() < end) {
    const value = await check()
    if (value) return value
    await delay(60)
  }
  throw new Error(name)
}

async function command(name) {
  write('command.tmp', name)
  renameSync(root + '/command.tmp', root + '/command')
  await until(name, () => host().ack === name)
  if (!host().active || host().count !== 1 || host().pid !== child().pid) throw new Error('unpaired')
}

// [LAW:effects-at-boundaries] Keep only derived measurements of the isolated widget.
async function view(page, terminal) {
  const box = await terminal.boundingBox()
  if (!box || box.x < 0 || box.y < 0) throw new Error('no viewport')
  const png = await page.screenshot({clip: box, timeout: 3500})
  const raster = await page.evaluate(async bytes => {
    const bitmap = await createImageBitmap(new Blob([new Uint8Array(bytes)], {type: 'image/png'}))
    const {width, height} = bitmap
    const ctx = new OffscreenCanvas(width, height).getContext('2d')
    ctx.drawImage(bitmap, 0, 0)
    const pixels = ctx.getImageData(0, 0, width, height).data
    let count = 0, x0 = width, x1 = 0, y0 = height, y1 = 0
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i+1] - pixels[i] < 130 || pixels[i+1] - pixels[i+2] < 100) continue
      const x = (i/4) % width, y = Math.floor(i/(4*width))
      x0 = Math.min(x0, x)
      x1 = Math.max(x1, x+1)
      y0 = Math.min(y0, y)
      y1 = Math.max(y1, y+1)
      count++
    }
    return {width, height, count, bounds: count ? [x0, y0, x1, y1] : null}
  }, [...png])
  return {css: [box.width, box.height], raster}
}

async function observe(page) {
  const screen = page.locator('.xterm-screen:visible')
  await until('single widget', async () => (await screen.count()) === 1 && existsSync(root + '/sample.json')
    && existsSync(root + '/report.json') && host().pid, 23000)
  result.policy = await page.evaluate(() => ({
    protocol: location.protocol, secureContext: isSecureContext, node: typeof process !== 'undefined',
    clipboardPolicy: document.permissionsPolicy?.allowsFeature('clipboard-read') ?? null
  }))
  await command('identify')
  result.empty = await view(page, screen)
  write('paint')
  async function sample(name, index) {
    await command('check-' + name)
    const image = await until('marker ' + name, async () => {
      const current = await view(page, screen)
      if (current.raster.count > result.empty.raster.count) return current
    }, 5000)
    write(name)
    await until('position ' + name, () => child().sizes.length > index)
    return image
  }
  result.first = await sample('first', 0)
  const [cols, rows] = child().sizes[0].grid
  // [LAW:verifiable-goals] No click on the OSC 8 row. Row two is a local provider over plain text.
  const target = async (column, row) => {
    const box = await screen.boundingBox()
    await page.mouse.move(box.x + (column + .5) * box.width/cols, box.y + (row + .5) * box.height/rows)
  }
  const hover = async col => {
    await target(1, 3)
    await target(col, 0)
    await delay(750)
    return page.evaluate(() => ({
      pointer: !!document.querySelector('.xterm-cursor-pointer'),
      target: [...document.querySelectorAll('.monaco-hover, .workbench-hover')].some(
        el => el.getBoundingClientRect().width && el.textContent.includes('https://example.org/study'))
    }))
  }
  result.hover = [await hover(0), await hover(3), await hover(6)]
  async function click(label, column, revisit = true) {
    await command(label)
    const start = performance.now()
    const offered = host().offers.length
    if (revisit) {
      await target(3, 3)
      await delay(100)
      await target(column, 1)
    }
    await delay(350)
    const box = await screen.boundingBox()
    if (box.width !== result.first.css[0] || box.height !== result.first.css[1]) throw new Error('grid moved')
    const first = host().callbacks.length
    await page.keyboard.down('Meta')
    try {
      await page.mouse.down()
      await page.mouse.up()
    } finally {
      await page.keyboard.up('Meta')
    }
    await delay(500)
    const state = host()
    result.actions.push({label, column, revisit, provider: state.provider, first, end: state.callbacks.length,
      offered, offers: state.offers.length, elapsed_ms: Math.round(performance.now() - start)})
  }
  await click('left', 0)
  await click('right', 6)
  await click('positive', 3)
  await command('replace')
  await click('stationary', 3, false)
  await click('return', 3)
  await click('left-again', 0)
  await click('right-again', 6)
  await target(1, 3)
  await click('confirmed', 3)
  await target(1, 3)
  await command('dispose')
  await click('plain', 3)
  await target(1, 3)
  await command('resize')
  await until('widget resized', async () => Math.abs((await screen.boundingBox()).width - result.first.css[0]) > 20, 5000)
  result.second = await sample('second', 1)
  step('completed')
}

async function collect() {
  mkdirSync(profile + '/User', {recursive:true})
  mkdirSync(extension)
  mkdirSync(root + '/extensions')
  write('data/User/settings.json', JSON.stringify({
    'workbench.startupEditor':'none', 'terminal.integrated.shellIntegration.enabled':false,
    'terminal.integrated.gpuAcceleration':'off', 'terminal.integrated.enablePersistentSessions':false,
    'terminal.integrated.defaultLocation':'panel', 'workbench.colorTheme':'Default Dark Modern',
    'update.mode':'none', 'telemetry.telemetryLevel':'off', 'extensions.autoUpdate':false,
    'terminal.integrated.showOnStartup':'never', 'terminal.integrated.initialHint':false
  }))
  write('fixture/package.json', JSON.stringify({name:'terminal-pair', publisher:'local', version:'0.0.1',
    engines:{vscode:'^1.100.0'}, activationEvents:['onStartupFinished'], main:'./extension.cjs'}))
  write('fixture/extension.cjs', readFileSync(local('extension.cjs')))
  write('fixture/settings.json', JSON.stringify({root, python, child:local('child.py'), order}))
  const proc = spawn(app + '/MacOS/Code', [
    '--new-window', '--skip-welcome', '--skip-release-notes', '--disable-workspace-trust',
    '--user-data-dir=' + profile, '--extensions-dir=' + root + '/extensions',
    '--extensionDevelopmentPath=' + extension, '--remote-debugging-port=0'
  ], {cwd:root, env:{...process.env, HOME:root, CFFIXED_USER_HOME:root}, stdio:['ignore','ignore','pipe']})
  const exit = once(proc, 'exit')
  let endpoint, browser
  proc.stderr.on('data', bytes => {
    endpoint ??= bytes.toString().match(/DevTools listening on (ws:\/\/127\.0\.0\.1:\d+\/devtools\/browser\/[\w-]+)/)?.[1]
  })
  try {
    await until('dedicated endpoint', () => endpoint, 15000)
    browser = await chromium.connectOverCDP(endpoint, {timeout: 8000})
    result.chromium = browser.version()
    const page = await until('workbench', async () => {
      for (const candidate of browser.contexts().flatMap(context => context.pages())) {
        if (await candidate.locator('.monaco-workbench').isVisible()) return candidate
      }
    }, 20000)
    await observe(page)
  } finally {
    write('end')
    if (existsSync(root + '/report.json')) {
      const end = performance.now() + 4500
      while (!host().closed && performance.now() < end) await delay(80)
    }
    // [LAW:effects-at-boundaries] No pid, profile path, process logs or session identifiers in the record.
    if (existsSync(root + '/sample.json')) {
      const {pid, ...guest} = child()
      result.child = guest
      result.paired = existsSync(root + '/report.json') && host().pid === pid
    }
    if (existsSync(root + '/report.json')) {
      const {pid, ...editor} = host()
      result.editor = editor
    }
    if (browser?.isConnected()) {
      const control = await browser.newBrowserCDPSession()
      await control.send('Browser.close').catch(error => { result.browserClose = error.name })
      await browser.close()
    }
    if (!await Promise.race([exit, delay(3000, null, {ref:false})])) proc.kill('SIGTERM')
    if (!await Promise.race([exit, delay(4000, null, {ref:false})])) proc.kill('SIGKILL')
    result.exit = await exit
  }
}
try {
  await collect()
} catch (err) {
  result.failure = err.name
  process.exitCode = 1
} finally {
  rmSync(root, {recursive:true, force:true})
  result.removed = !existsSync(root)
  result.elapsed_ms = Math.round(performance.now() - start)
  console.log(JSON.stringify(result, null, 2))
}
