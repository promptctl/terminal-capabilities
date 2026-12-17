import headless from '@xterm/headless'
import {readFileSync} from 'node:fs'

// [LAW:verifiable-goals] Locate every painted cell before comparing with the live rectangle positions.
const results = []
for (const {grid: [cols, rows], bytes} of JSON.parse(readFileSync(0, 'utf8'))) {
  const term = new headless.Terminal({cols, rows, allowProposedApi: true})
  try {
    await new Promise(done => term.write(Buffer.from(bytes, 'hex'), done))
    const lines = [], spans = []
    const buffer = term.buffer.active
    for (let row = 0; row < rows; row++) {
      const line = buffer.getLine(buffer.viewportY + row)
      const text = line.translateToString(true)
      if (text) lines.push([row, text])
      for (let col = 0; col < cols; col++) {
        const cell = line.getCell(col)
        if (cell.isBgDefault()) continue
        const colour = cell.isBgRGB() ? cell.getBgColor() : 'indexed'
        const last = spans.at(-1)
        if (last && last[0] === row && last[2] === col && last[3] === colour) last[2]++
        else spans.push([row, col, col + 1, colour])
      }
    }
    results.push({cols, rows, lines, spans, cursor: [buffer.cursorX, buffer.cursorY]})
  } finally {
    term.dispose()
  }
}
console.log(JSON.stringify(results))
