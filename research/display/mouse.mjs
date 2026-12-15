/** M17.3 · Compare mouse events and units in a browser terminal and private tmux pane. */
import {chromium} from 'playwright-core'
import {createHash} from 'node:crypto'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {mkdtemp, readFile, rm} from 'node:fs/promises'
import {tmpdir, release} from 'node:os'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {createInterface} from 'node:readline'

const here = fileURLToPath(new URL('.', import.meta.url))
const repo = path.resolve(here, '../..')
const local = name => path.join(here, name)
const impl = name => path.join(repo, 'research/implementation', name)
const hash = async name => createHash('sha256').update(await readFile(name)).digest('hex')
const pkg = async name => JSON.parse(await readFile(path.join(here, 'node_modules', name, 'package.json')))
const record = {question: 'Q17.1', method: 'M17.3', utc: new Date().toISOString(),
  node: process.version, system: process.platform, release: release(),
  engine: (await pkg('@xterm/xterm')).version, playwright: (await pkg('playwright-core')).version,
  digests: {}, cases: [], cleanup: {browser_closed: false}}
for (const name of ['mouse.mjs', 'mouse_host.py', 'mouse_child.py', 'mouse_read.py', 'test_mouse.py', 'package-lock.json']) {
  const filename = name === 'mouse.mjs' || name === 'package-lock.json' ? local(name) : impl(name)
  record.digests[name] = await hash(filename)
}
record.prior_e22_sha256 = await hash(path.join(repo, 'research/foundations/macos/E22.json'))

const modes = [
  {id: 'reset-control', set: []},
  {id: 'legacy-1000', set: [1000]},
  {id: 'sgr-1000', set: [1000, 1006]},
  {id: 'sgr-1002', set: [1002, 1006]},
  {id: 'sgr-1003', set: [1003, 1006]},
  {id: 'pixel-1016', set: [1000, 1006, 1016]}
]
const routes = [{name: 'direct', option: 'none'}, {name: 'pane', option: 'off'}]
const reserved = {id: 'tmux-reserved', set: [1002, 1006]}

function input(child, value) {
  if (!child.stdin.write(JSON.stringify(value) + '\n')) return new Promise(resolve => child.stdin.once('drain', resolve))
  return Promise.resolve()
}

async function exercise(browser, item, route) {
  const temp = await mkdtemp(path.join(tmpdir(), 'tc-mouse-'))
  const page = await browser.newPage({viewport: {width: 960, height: 600}, deviceScaleFactor: 1})
  const child = spawn('python3', ['-I', impl('mouse_host.py'), '--route', route.name,
    '--mouse-option', route.option, '--modes', item.set.join(','), '--record', path.join(temp, 'app.json'),
    '--root', temp, '--child', impl('mouse_child.py')], {stdio: ['pipe', 'pipe', 'pipe']})
  let lines
  const completed = once(child, 'close')
  const result = {id: item.id, set: item.set, route: route.name, mouse_option: route.option,
    stimuli: [], outer: [], errors: [], host_stderr: '', cleanup: {page_closed: false}}
  let active = 'setup'
  let stream = Promise.resolve()
  const sendInput = async (bytes, binary = false) => {
    const hex = (binary ? Buffer.from(Array.from(bytes, value => value.charCodeAt(0))) : Buffer.from(bytes, 'utf8')).toString('hex')
    result.outer.push({stimulus: active, hex})
    await input(child, {input: hex})
  }
  try {
    child.stderr.on('data', chunk => { result.host_stderr += chunk.toString('utf8') })
    await page.route('**/*', route => route.abort())
    page.on('pageerror', error => result.errors.push(error.name))
    await page.addStyleTag({path: local('node_modules/@xterm/xterm/css/xterm.css')})
    await page.addScriptTag({path: local('node_modules/@xterm/xterm/lib/xterm.js')})
    await page.exposeFunction('sendInput', sendInput)
    await page.evaluate(() => {
      document.body.style.margin = '0'
      document.body.style.overflow = 'hidden'
      document.documentElement.style.overflow = 'hidden'
      document.body.style.width = 'fit-content'
      window.term = new Terminal({cols: 80, rows: 24, fontSize: 18, allowProposedApi: true,
        windowOptions: {getWinSizePixels: true, getCellSizePixels: true, getWinSizeChars: true}})
      term.open(document.body)
      term.onData(data => {
        window.mouseData = (window.mouseData || Promise.resolve()).then(() => window.sendInput(data))
      })
      term.onBinary(data => {
        window.mouseData = (window.mouseData || Promise.resolve()).then(() => window.sendInput(data, true))
      })
      term.focus()
      window.flushMouseData = () => window.mouseData || Promise.resolve()
    })

    const hostEvents = []
    lines = createInterface(child.stdout)
    lines.on('line', line => {
      const event = JSON.parse(line)
      hostEvents.push(event)
      if (event.kind === 'output') {
        stream = stream.then(() => page.evaluate(hex => new Promise(resolve =>
          term.write(new Uint8Array(hex.match(/../g)?.map(value => parseInt(value, 16)) ?? []), resolve)), event.hex))
      } else if (event.kind === 'ready') result.host = event.host
      else if (event.kind === 'closed') result.host = event.host
    })
    const pageText = () => page.evaluate(() => Array.from({length: term.rows}, (_, row) =>
      term.buffer.active.getLine(term.buffer.active.baseY + row)?.translateToString(true) ?? '').join('\n'))
    async function flush() {
      await page.evaluate(() => window.flushMouseData())
      await stream
    }
    async function waitForText(text, timeout = 4000) {
      await page.waitForFunction(value => Array.from({length: term.rows}, (_, row) =>
        term.buffer.active.getLine(term.buffer.active.baseY + row)?.translateToString(true) ?? '').join('\n').includes(value), text, {timeout})
      await flush()
    }
    async function boundary(label) {
      active = label
      const count = result.stimuli.length + 1
      await input(child, {input: Buffer.from([31]).toString('hex')})
      await waitForText(`ACK${String(count).padStart(2, '0')}`)
      result.stimuli.push({id: label, segment: count, grid: await page.evaluate(() => [term.cols, term.rows]),
        visible: await pageText()})
    }
    async function geometry() {
      return page.evaluate(() => {
        const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
        return {left: rect.left, top: rect.top, width: rect.width, height: rect.height,
          cols: term.cols, rows: term.rows, cellCss: [rect.width / term.cols, rect.height / term.rows],
          scale: devicePixelRatio}
      })
    }
    async function point(column, row) {
      const grid = await geometry()
      return {x: grid.left + (column - .5) * grid.cellCss[0], y: grid.top + (row - .5) * grid.cellCss[1]}
    }
    async function moveTo(label, column, row) {
      active = label
      const pos = await point(column, row)
      await page.mouse.move(pos.x, pos.y)
      await flush()
      await boundary(label)
      return {position: pos, geometry: await geometry()}
    }

    await waitForText('READY')
    result.before = {geometry: await geometry(), text: await pageText(), hostEvents: hostEvents.slice()}
    const samples = {}
    samples.press = await moveTo('press-position', 4, 4)
    active = 'press-release'
    await page.mouse.down()
    await page.mouse.up()
    await flush()
    await boundary('press-release')
    samples.move = await moveTo('motion', 7, 4)
    active = 'stationary'
    const stationary = await point(7, 4)
    await page.mouse.move(stationary.x, stationary.y)
    await flush()
    await boundary('stationary')
    samples.stationary = {position: stationary, geometry: await geometry()}
    active = 'outside-cell'
    const outside = await page.evaluate(() => {
      const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
      return {x: rect.right + 12, y: rect.bottom + 12}
    })
    await page.mouse.move(outside.x, outside.y)
    await page.mouse.down()
    await page.mouse.up()
    await flush()
    await boundary('outside-cell')
    samples.outside = {position: outside, geometry: await geometry()}
    await page.evaluate(() => term.focus())
    samples.drag = await moveTo('drag-position', 9, 4)
    active = 'drag-down'
    await page.mouse.down()
    await flush()
    await boundary('drag-down')
    active = 'drag-move'
    const drag = await point(12, 6)
    await page.mouse.move(drag.x, drag.y)
    await flush()
    await boundary('drag-move')
    active = 'drag-release'
    await page.mouse.up()
    await flush()
    await boundary('drag-release')
    samples.wheel = await moveTo('wheel-position', 15, 8)
    active = 'wheel'
    await page.mouse.wheel(0, -120)
    await page.mouse.wheel(0, 120)
    await flush()
    await boundary('wheel')
    samples.shift = await moveTo('shift-position', 20, 9)
    active = 'shift-click'
    await page.keyboard.down('Shift')
    await page.mouse.down()
    await page.mouse.up()
    await page.keyboard.up('Shift')
    await flush()
    await boundary('shift-click')
    samples.control = await moveTo('control-position', 24, 10)
    active = 'control-click'
    await page.keyboard.down('Control')
    await page.mouse.down()
    await page.mouse.up()
    await page.keyboard.up('Control')
    await flush()
    await boundary('control-click')
    samples.reserved = await moveTo('reserved-position', 28, 11)
    active = 'reserved-shift-click'
    await page.keyboard.down('Shift')
    await page.mouse.down({button: 'middle'})
    await page.mouse.up({button: 'middle'})
    await page.keyboard.up('Shift')
    await flush()
    await boundary('reserved-shift-click')
    active = 'keyboard-control'
    await page.keyboard.type('x')
    await flush()
    await boundary('keyboard-control')

    active = 'resize'
    await page.evaluate(() => term.resize(64, 20))
    await input(child, {resize: [64, 20]})
    await new Promise(resolve => setTimeout(resolve, 80))
    await flush()
    result.resize = {geometry: await geometry(), text: await pageText(), hostEvents: hostEvents.slice(-2)}
    samples.resized = await moveTo('resized-position', 8, 7)
    active = 'resized-click'
    await page.mouse.down()
    await page.mouse.up()
    await flush()
    await boundary('resized-click')
    result.samples = samples
    result.finalGrid = await page.evaluate(() => [term.cols, term.rows])
    active = 'close'
    await input(child, {close: true})
    const [code, signal] = await completed
    result.hostExit = {code, signal}
    await stream
    const app = JSON.parse(await readFile(path.join(temp, 'app.json'), 'utf8'))
    result.app = app
    if (route.name === 'pane' && result.host?.cleanup?.session_absent !== true) throw new Error('private session cleanup failed')
  } catch (error) {
    result.failure = error.name
    result.message = error.message
    if (child.exitCode === null) {
      try {
        await input(child, {close: true})
        const exited = await Promise.race([completed.then(() => true), new Promise(resolve => setTimeout(() => resolve(false), 1500))])
        if (!exited && child.exitCode === null) child.kill('SIGTERM')
      } catch (cleanupError) {
        result.cleanup.host_error = cleanupError.name
        if (child.exitCode === null) child.kill('SIGTERM')
      }
      await completed
    }
  } finally {
    try {
      await page.evaluate(() => term?.dispose())
      result.cleanup.page_disposed = true
    } catch (cleanupError) {
      result.cleanup.page_disposed = false
      result.cleanup.page_dispose_error = cleanupError.name
    }
    try {
      await page.close()
      result.cleanup.page_closed = page.isClosed()
    } catch (cleanupError) {
      result.cleanup.page_closed = page.isClosed()
      result.cleanup.page_close_error = cleanupError.name
    }
    try {
      await rm(temp, {recursive: true, force: true})
      result.cleanup.temp_removed = true
    } catch (cleanupError) {
      result.cleanup.temp_removed = false
      result.cleanup.temp_remove_error = cleanupError.name
    }
  }
  return result
}

let browser
try {
  browser = await chromium.launch({channel: 'chrome', headless: true})
  record.chrome = browser.version()
  for (const item of modes) {
    for (const route of routes) {
      record.cases.push(await exercise(browser, item, route))
    }
  }
  record.cases.push(await exercise(browser, reserved, {name: 'pane', option: 'on'}))
} catch (error) {
  record.failure = error.name
  record.message = error.message
} finally {
  if (browser) {
    await browser.close()
    record.cleanup.browser_closed = !browser.isConnected()
  }
  console.log(JSON.stringify(record, null, 2))
}
