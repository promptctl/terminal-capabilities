import {capture} from '../foundations/chrome.mjs'

const first = {provider: 'A', registration: 1, label: 'there', uri: 'https://example.org/one', frame: 1}
const changes = {
  provider: {provider: 'B', registration: 2},
  uri: {frame: 2, uri: 'https://example.org/two'},
  label: {frame: 2, label: 'other'},
  repaint: {frame: 2}
}
const columns = [1, 2, 3, 4, 5, 6, 7]

// [LAW:verifiable-goals] The installed handler closes over its registration, never the latest expected value.
async function draw(page, state, fresh, plain = false) {
  return page.evaluate(async ({state, fresh, plain}) => {
    const {provider, registration, label, uri} = state
    const handler = {activate: (_, target, range) => {
      window.hits.push({provider, registration, uri: target, accepted: true,
        row: range.start.y, start: range.start.x, end: range.end.x, lastRow: range.end.y})
    }}
    if (fresh) {
      window.hits = []
      window.term = new Terminal({cols: 80, rows: 21, fontSize: 16, allowProposedApi: true, linkHandler: handler})
      term.open(document.body)
    } else if (registration !== 1) {
      term.options.linkHandler = handler
    }
    const sent = fresh || state.frame !== 1
      ? '\x1b[H['+(plain ? label : '\x1b]8;;'+uri+'\x1b\\'+label+'\x1b]8;;\x1b\\')+']' : ''
    if (sent) await write(term, sent)
    await painted()
    const line = term.buffer.active.getLine(0)
    const box = document.querySelector('.xterm-screen').getBoundingClientRect()
    return {sent, text: line.translateToString(true),
      rendered: document.querySelector('.xterm-rows').firstChild.textContent.trimEnd(),
      grid: [term.cols, term.rows], x: box.x, y: box.y, dx: box.width/term.cols, dy: box.height/term.rows,
      uris: Array.from({length: 7}, (_, i) => {
        const id = line.getCell(i).extended.urlId
        return id ? term._core._oscLinkService.getLinkData(id).uri : null
      })}
  }, {state, fresh, plain})
}

async function click(page, geometry, column, move) {
  const {x, y, dx, dy} = geometry
  if (move) {
    await page.mouse.move(x + dx, y + 2.5*dy)
    await page.mouse.move(x + (column - .5)*dx, y + dy/2)
    await page.evaluate(() => painted())
  }
  const pointer = await page.evaluate(() => !!document.querySelector('.xterm-cursor-pointer'))
  await page.mouse.down()
  await page.mouse.up()
  const callbacks = await page.evaluate(() => hits.splice(0))
  return {column, pointer, callbacks}
}

async function visit(page, name, state, column) {
  const started = performance.now()
  const before = column && await draw(page, first, true)
  const prime = column && await click(page, before, column, true)
  const display = await draw(page, state, !column, name === 'plain')
  const stationary = column && await click(page, display, column, false)
  const moved = []
  for (const i of columns) moved.push(await click(page, display, i, true))
  await page.mouse.move(0, 0)
  const disposed = await page.evaluate(() => {
    term.dispose()
    return !document.querySelector('.xterm-screen') && hits.length === 0
  })
  return {name, state, before, prime, display, stationary, moved, disposed, ms: performance.now()-started}
}

await capture(import.meta.url, 'Q31.1', 'M31.1', null, async page => {
  const visits = []
  for (const [name, change] of Object.entries(changes)) {
    for (const column of [...columns, null]) visits.push(await visit(page, name, {...first, ...change}, column))
  }
  visits.push(await visit(page, 'plain', first, null))
  return {visits, pages: page.context().pages().map(p => p.url())}
})
