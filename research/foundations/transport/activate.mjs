// Feed each retained history to a fresh browser endpoint before observing its clicks.
import {readFileSync} from 'node:fs'
import {capture, digest} from '../chrome.mjs'

const files = process.argv.slice(2)
await capture(import.meta.url, 'Q16.1', 'M16.1b', null, async page => {
  const receivers = {}
  for (const file of files) {
    const run = JSON.parse(readFileSync(file))
    for (const [name, item] of Object.entries(run.cases)) {
      if (item.failure) continue
      if (name in receivers) throw new Error('Duplicate successful case')
      const frames = []
      receivers[name] = frames
      await page.evaluate(() => {
        window.callbacks = []
        window.term = new Terminal({allowProposedApi: true, cols: 80, rows: 24, fontSize: 13,
          linkHandler: {activate: (_, uri) => callbacks.push(uri)}})
        term.open(document.body)
      })
      for (const {stage, events, grid} of item.frames) {
        const sample = await page.evaluate(async ({events, size}) => {
          if (term.cols !== size[0] || term.rows !== size[1]) term.resize(...size)
          for (const e of events) {
            const data = Uint8Array.from(e.data.match(/../g), b => parseInt(b, 16))
            await write(term, data)
          }
          await painted()
          const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
          const buffer = term.buffer.active
          const labels = []
          for (let row = 0; row < term.rows; row++) {
            const text = buffer.getLine(buffer.viewportY + row).translateToString(true)
            const col = text.indexOf('[there]END')
            if (col !== -1) labels.push({row, col})
          }
          if (labels.length !== 1) throw new Error('Ambiguous label')
          return {...labels[0], x: rect.x, y: rect.y, w: rect.width / term.cols, h: rect.height / term.rows}
        }, {events, size: grid.size})
        const clicks = []
        const y = sample.y + (sample.row + .5) * sample.h
        for (const offset of [0, 3, 6]) {
          const x = sample.x + (sample.col + offset + .5) * sample.w
          await page.mouse.move(x, y)
          await page.evaluate(() => painted())
          await page.mouse.click(x, y)
          clicks.push([offset, await page.evaluate(() => callbacks.splice(0))])
        }
        frames.push({stage, sample, clicks})
        await page.mouse.move(sample.x + 5, y + sample.h * 2)
        await page.evaluate(() => painted())
      }
      await page.evaluate(() => term.dispose())
    }
  }
  return {sources: files.map(digest), receivers}
})
