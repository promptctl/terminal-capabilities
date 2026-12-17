import headless from '@xterm/headless'
import {readFileSync} from 'node:fs'

// [LAW:verifiable-goals] Inspect the label, both neighbours and the entire visible report.
const grids = []
for (const hex of JSON.parse(readFileSync(0, 'utf8'))) {
  const term = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  try {
    await new Promise(done => term.write(Buffer.from(hex, 'hex'), done))
    const {viewportY} = term.buffer.active
    const rows = [], labels = []
    for (let i = 0; i < 24; i++) {
      const line = term.buffer.active.getLine(viewportY + i)
      const text = line.translateToString(true)
      if (text) rows.push(text)
      const pos = text.indexOf('[there]END')
      if (pos < 0) continue
      labels.push(Array.from({length: 7}, (_, j) => {
        const cell = line.getCell(pos + j)
        const id = cell.extended.urlId
        return [cell.isFgDefault() ? null : cell.isFgPalette() ? cell.getFgColor() : 'rgb',
          id ? term._core._oscLinkService.getLinkData(id).uri : null]
      }))
    }
    grids.push({rows, labels, viewportY})
  } finally {
    term.dispose()
  }
}
console.log(JSON.stringify(grids))
