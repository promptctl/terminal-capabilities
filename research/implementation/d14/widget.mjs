// The observer receives bytes only. Never import the capability library into this module.
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {join} from 'node:path'

const display = process.argv[2]
const lib = join(display, 'node_modules/@xterm/xterm')
export const facts = JSON.parse(readFileSync(0, 'utf8'))

export async function observe(collect) {
  const {chromium} = createRequire(join(display, 'package.json'))('playwright-core')
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  const result = {chrome: browser.version(), engine: JSON.parse(readFileSync(join(lib, 'package.json'))).version, errors: []}
  try {
    const page = await browser.newPage()
    page.on('pageerror', err => result.errors.push(err.message))
    await page.route('**/*', route => route.abort())
    await page.addStyleTag({path: join(lib, 'css/xterm.css')})
    await page.addScriptTag({path: join(lib, 'lib/xterm.js')})
    async function open(cols = 16, rows = 6) {
      await page.evaluate(([cols, rows]) => {
        const t = window.term = new Terminal({cols, rows, scrollback: 40, allowProposedApi: true, cursorBlink: false})
        t.open(document.body)
        t.focus()
        window.reads = []
        t.onData(data => window.reads.push(data))
      }, [cols, rows])
    }
    const send = bytes => page.evaluate(async bytes => {
      const t = window.term
      await new Promise(done => t.write(new TextEncoder().encode(bytes), done))
      await new Promise(requestAnimationFrame)
      await new Promise(requestAnimationFrame)
      const b = t.buffer.active
      const dom = t.element.querySelector('.xterm-rows')
      const {scrollTop, scrollBottom} = t._core._bufferService.buffer
      return {bytes, ms: performance.now(), reply: window.reads.splice(0).join(''), screen: b.type,
        hidden: t._core.coreService.isCursorHidden, painted: !!dom.querySelector('.xterm-cursor'),
        cursor: [b.cursorX, b.cursorY], base: b.baseY, region: [scrollTop, scrollBottom],
        wrap: t.modes.wraparoundMode, origin: t.modes.originMode,
        lines: Array.from({length: b.length}, (_, i) => b.getLine(i).translateToString(true)),
        dom: Array.from(dom.children, row => row.textContent.replaceAll('\u00a0', ' ').trimEnd())}
    }, bytes)
    const dispose = () => page.evaluate(() => { window.term.dispose(); return !document.querySelector('.xterm') })
    result.cases = await collect({page, open, send, dispose})
    await page.close()
    result.closed = page.isClosed()
  } finally { await browser.close() }
  console.log(JSON.stringify({...result, disconnected: !browser.isConnected()}))
}
