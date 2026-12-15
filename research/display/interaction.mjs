// One isolated GUI widget per transition. Preserve raw controls and independent parser state.
import {createHash} from 'node:crypto'
import {readFileSync, writeFileSync} from 'node:fs'
import {release} from 'node:os'
import {fileURLToPath} from 'node:url'
import {chromium} from 'playwright-core'

async function screen(variant) {
  const t = new Terminal({cols: 12, rows: 6, scrollback: 20, allowProposedApi: true})
  const log = {}
  const start = performance.now()
  async function write(step, bytes) {
    await new Promise(done => t.write(bytes, done))
    const b = t.buffer.active
    log[step] = {bytes, ms: performance.now() - start, type: b.type, hidden: t._core.coreService.isCursorHidden,
      cursor: [b.cursorX, b.cursorY], base: b.baseY,
      lines: Array.from({length: b.length}, (_, i) => b.getLine(i).translateToString(true))}
  }
  try {
    t.open(document.body)
    await write('main', 'HISTORY\r\nMAIN\r\n\r\n\r\n\r\n\r\n\x1b[3;4H')
    await write('enter', '\x1b[?1049h\x1b[?25l\x1b[2;3HA')
    await write('move', '\x1b[2B\x1b[3CB')
    await write('saved', '\x1b7\x1b[1;1HX\x1b8C')
    await write('line', '\x1b[4;7H\x1b[K')
    await write('display', '\x1b[2;1H\x1b[J')
    await write('scroll', '\x1b[2;4r\x1b[5;1HG\x1b[2;1H2\r\n3\r\n4\r\n5')
    await write('wrap', '\x1b[r\x1b[?7h\x1b[1;12HWZ')
    await write('nowrap', '\x1b[?7l\x1b[4;12HWZ\x1b[?7h')
    await write('alternate', '\x1b[6;1HALT')
    if (variant === 'cancel') throw new Error('cancel')
  } catch (e) {
    if (e.message !== 'cancel') throw e
    log.cancelled = true
  } finally {
    try {
      await write('final', '\x1b[?25h' + (variant === 'omit' ? '' : '\x1b[?1049l'))
    } finally {
      t.dispose()
      log.disposed = true
    }
  }
  return log
}

async function events({paste, focus, withhold, cancel}) {
  const t = new Terminal({cols: 24, rows: 6, allowProposedApi: true})
  const log = []
  const start = performance.now()
  const write = bytes => new Promise(done => t.write(bytes, done))
  let data = ''
  const modes = () => [t.modes.sendFocusMode, t.modes.bracketedPasteMode]
  const sub = t.onData(s => { data += s })
  try {
    t.open(document.body)
    const toggle = (mode, on) => '\x1b[?' + mode + (on ? 'h' : 'l')
    await write(toggle(1004, focus) + toggle(2004, paste))
    const stage = (phase, sent, extra = {}) => {
      log.push({phase, sent, data, ms: performance.now() - start, modes: modes(), ...extra})
      data = ''
    }
    stage('parent', toggle(1004, focus) + toggle(2004, paste))
    for (const ending of ['suspend', cancel ? 'cancel' : 'exit']) {
      const owned = []
      for (const mode of [1004, 2004]) {
        const query = '\x1b[?' + mode + '$p'
        await write(query)
        const answer = withhold ? '' : data
        stage('query', query, {answer})
        if (answer === '\x1b[?' + mode + ';2$y') {
          await write(toggle(mode, true))
          owned.push(mode)
          stage('acquire', toggle(mode, true))
        }
      }
      try {
        t.focus()
        t.blur()
        const focusBytes = data
        data = ''
        t.paste('a\x1b[?2004;1$yb')
        stage('events', '', {focusBytes, forwarded: focusBytes + data, suppressed: data})
        if (ending === 'cancel') throw new Error('cancel')
      } catch (e) {
        if (e.message !== 'cancel') throw e
      } finally {
        const release = owned.reverse().map(m => toggle(m, false)).join('')
        if (release) await write(release)
        stage(ending, release)
        t.paste('next')
        stage('next', '')
      }
    }
  } finally {
    sub.dispose()
    t.dispose()
  }
  return {log, disposed: true}
}

const code = process.argv[2]
if (!['E59', 'E63'].includes(code)) throw Error('Expected E59 or E63')
const local = name => fileURLToPath(new URL('node_modules/@xterm/xterm/' + name, import.meta.url))
const hash = path => createHash('sha256').update(readFileSync(path)).digest('hex')
const browser = await chromium.launch({channel: 'chrome'})
const record = {question: code === 'E59' ? 'Q14.1' : 'Q17.1', method: code === 'E59' ? 'M14.3' : 'M17.4',
  utc: new Date().toISOString(), node: process.version, chrome: browser.version(), system: release(),
  engine: JSON.parse(readFileSync(local('package.json'))).version, recorder: hash(new URL(import.meta.url)),
  lock: hash(new URL('package-lock.json', import.meta.url)), runs: []}
const variants = []
if (code === 'E59') variants.push('normal', 'cancel', 'omit')
else for (const focus of [true, false]) for (const paste of [true, false])
  for (const withhold of [true, false]) for (const cancel of [true, false]) variants.push({focus, paste, withhold, cancel})
try {
  for (const variant of variants) {
    const page = await browser.newPage()
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    await page.addStyleTag({path: local('css/xterm.css')})
    await page.addScriptTag({path: local('lib/xterm.js')})
    const result = code === 'E59' ? await page.evaluate(screen, variant) : await page.evaluate(events, variant)
    await page.close()
    record.runs.push({variant, result, errors, closed: page.isClosed()})
  }
} finally {
  await browser.close()
}
record.disconnected = !browser.isConnected()
writeFileSync(process.argv[3], JSON.stringify(record, null, 2) + '\n', {flag: 'wx'})
