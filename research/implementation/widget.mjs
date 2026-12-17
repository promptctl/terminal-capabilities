import {readFileSync} from 'node:fs'
import {capture} from '../foundations/chrome.mjs'

// [LAW:verifiable-goals] Brackets, label and handler are observed on a fresh terminal for each frame.
const frames = JSON.parse(readFileSync(0, 'utf8'))
await capture(import.meta.url, 'Q13.1', 'M13.10b', undefined, async page => {
  const cases = []
  for (const frame of frames) {
    const cells = await page.evaluate(async frame => {
      window.targets = []
      window.term = new Terminal({cols: 80, rows: 21, fontSize: 16,
        linkHandler: {activate: (_, uri) => targets.push({provider: 'viewer', uri})}})
      term.open(document.body)
      await write(term, new Uint8Array(frame))
      await painted()
      const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
      const line = term.buffer.active.getLine(0)
      return {x: rect.x, y: rect.y, w: rect.width / term.cols, h: rect.height / term.rows,
        text: line.translateToString(true), grid: [term.cols, term.rows],
        colours: Array.from({length: 7}, (_, i) => {
          const cell = line.getCell(i)
          return cell.isFgDefault() ? null : cell.getFgColor()
        })}
    }, [...Buffer.from(frame, 'hex')])
    const clicks = []
    for (const col of [0, 3, 6]) {
      const x = cells.x + (col + .5) * cells.w
      const y = cells.y + cells.h / 2
      await page.mouse.move(x, y)
      await page.evaluate(() => painted())
      await page.mouse.click(x, y)
      clicks.push(await page.evaluate(() => targets.splice(0)))
    }
    await page.mouse.move(0, 0)
    const disposed = await page.evaluate(() => {
      term.dispose()
      return !document.querySelector('.xterm-screen')
    })
    cases.push({frame, cells, clicks, disposed})
  }
  return {cases}
})
