import {capture} from '../../foundations/chrome.mjs'
import {sweep, sweepHash} from './sweep.mjs'

await capture(import.meta.url, 'Q31.1', 'M31.2', null, async page => {
  const comparisons = []
  for (const order of ['AB','BA']) {
    const result = {order, actions: [], widgets: []}
    await page.evaluate(() => { window.events = []; window.offers = [] })
    await sweep(page, {
      editor: false,
      grid: () => page.evaluate(() => [term.cols, term.rows]),
      events: () => page.evaluate(() => events),
      async open() {
        const registration = result.widgets.length+1
        const stored = await page.evaluate(async registration => {
          const label = '\x1b]8;;https://example.org/osc\x1b\\there\x1b]8;;\x1b\\'
          window.term = new Terminal({cols: 80, rows: 21, fontSize: 16, allowProposedApi: true,
            linkHandler: {activate: (_, uri, range) => events.push({kind: 'callback', provider: 'osc',
              registration, uri, start: range.start.x, end: range.end.x, row: range.start.y})}})
          term.open(document.body)
          await write(term,'['+label+'] BOTH\r\n[there] PLUGIN\r\n['+label+'] TARGET\r\n[there] EMPTY\r\n')
          await painted()
          return Array.from({length:4}, (_, y) => Array.from({length:7}, (_, x) => {
            const id = term.buffer.active.getLine(y).getCell(x).extended.urlId
            return id ? term._core._oscLinkService.getLinkData(id).uri : null
          }))
        }, registration)
        result.stored ??= []
        result.stored.push(stored)
      },
      async arm() {},
      async install(provider, registration) {
        await page.evaluate(({provider, registration}) => {
          window.extension?.dispose()
          // [LAW:verifiable-goals] An offer and a successful activation have independent records.
          window.extension = term.registerLinkProvider({
            provideLinks(row, done) {
              if (row !== 1 && row !== 2) return done([])
              offers.push({name: provider, registration, row})
              const range = {start: {x:2, y:row}, end: {x:6, y:row}}
              done([{text: 'there', range, activate: () => events.push({kind: 'callback', provider, registration,
                uri: 'action-'+provider, start: range.start.x, end: range.end.x, row})}])
            }
          })
        }, {provider, registration})
      },
      async close() {
        const removed = await page.evaluate(() => {
          window.extension.dispose()
          term.dispose()
          return !document.querySelector('.xterm-screen')
        })
        if (!removed) throw Error('widget remained')
      }
    }, order, result)
    result.offers = await page.evaluate(() => offers)
    comparisons.push(result)
  }
  return {comparisons, sweepHash, pages: page.context().pages().map(p => p.url())}
})
