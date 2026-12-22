// M09.4b. Keep all drawing and private copy handling in the installed consumer.
import {once} from 'node:events'
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {join} from 'node:path'
import {detectGeometry, watchLayout} from 'terminal-capabilities'

const labels = ['Aب12סZ', 'Qس34בK']
function table(source, samples) {
  const context = {id: 'table', font: 'Menlo', providers: [
    {name: 'simple', version: '1', measure: label => [...label].length},
    {name: 'table', version: '1', measure: label => [...label].reduce((n, c) => n + (c === '中' ? 2 : 1), 0)}
  ]}
  const live = watchLayout(source, () => ({context, samples}))
  const original = live.current
  const frames = [], retired = []
  function draw({geometry, width}) {
    const label = labels[frames.length]
    const advance = width?.measure(label)
    const row = advance?.action === 'fit' ? label + '.'.repeat(geometry.columns - advance.cells - 1) + '|' : label
    frames.push({columns: geometry.columns, rows: geometry.rows, models: width?.compatible, advance, row})
  }
  draw(original)
  const off = live.subscribe(view => retired.push(view.geometry.columns))
  const stop = live.subscribe(draw)
  off()
  function finish() {
    const accepted = live.calibrate(original, samples)
    const columns = live.current.geometry.columns
    stop()
    live.close()
    return {frames, retired, accepted, columns}
  }
  return {frames, live, finish}
}

async function terminal(samples) {
  const out = process.stdout
  const counts = []
  const listeners = () => counts.push(out.listenerCount('resize'))
  listeners()
  const initial = detectGeometry(out).columns
  listeners()
  const {frames, live, finish} = table(out, samples)
  listeners()
  const handoff = once(process.stdin, 'data')
  const ready = new Promise(resolve => live.subscribe(resolve))
  out.write(frames[0].row)
  console.error('drawn')
  await ready
  out.write(frames[1].row)
  const result = finish()
  listeners()
  console.error('closed')
  const [line] = await handoff
  process.stdin.pause()
  console.error(JSON.stringify({...result, initial, counts, next: line.toString()}))
}

async function widget(base) {
  const {chromium} = createRequire(join(base, 'package.json'))('playwright-core')
  const lib = join(base, 'node_modules/@xterm/xterm')
  const engine = JSON.parse(readFileSync(join(lib, 'package.json'))).version
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  const errors = []
  try {
    const page = await browser.newPage()
    page.on('pageerror', error => errors.push(error.name))
    await page.addStyleTag({path: join(lib, 'css/xterm.css')})
    await page.addScriptTag({path: join(lib, 'lib/xterm.js')})
    const setup = await page.evaluate(async () => {
      const t = window.term = new window.Terminal({cols: 20, rows: 6, fontFamily: 'Menlo', allowProposedApi: true})
      t.open(document.body)
      window.sizes = []
      t.onResize(size => window.sizes.push(size))
      const samples = []
      for (const text of ['x', '中']) {
        await new Promise(done => t.write('\r' + text, done))
        samples.push({text, cells: t.buffer.active.cursorX})
      }
      return {columns: t.cols, rows: t.rows, samples}
    })
    let size = setup
    const {frames, live, finish} = table(() => detectGeometry({kind: 'browser', columns: size.columns, rows: size.rows}), setup.samples)
    function observe(row) {
      return page.evaluate(async row => {
        const t = window.term
        t.clearSelection()
        await new Promise(done => t.write('\x1b[2J\x1b[H' + row, done))
        const line = i => t.buffer.active.getLine(i)
        t.select(0, 0, 6)
        const sink = new DataTransfer()
        const event = new ClipboardEvent('copy', {clipboardData: sink, bubbles: true, cancelable: true})
        t.element.dispatchEvent(event)
        return {cols: t.cols, rows: t.rows, last: line(0).getCell(t.cols - 1).getChars(),
          first: line(0).translateToString(true), next: line(1).translateToString(true),
          selection: t.getSelection(), handled: event.defaultPrevented, copied: sink.getData('text/plain')}
      }, row)
    }
    const first = await observe(frames[0].row)
    const events = await page.evaluate(() => { window.term.resize(14, 6); return window.sizes })
    for (const event of events) {
      size = {columns: event.cols, rows: event.rows}
      live.refresh()
    }
    const second = await observe(frames[1].row)
    const overflow = await observe(frames[0].row)
    const result = finish()
    await page.evaluate(() => window.term.dispose())
    await page.close()
    return {...result, setup, events, first, second, overflow, errors, closed: page.isClosed(), chrome: browser.version(), engine}
  } finally { await browser.close() }
}

if (process.argv[2] === 'widget') console.log(JSON.stringify(await widget(process.argv[3])))
else await terminal(JSON.parse(process.argv[2]))
