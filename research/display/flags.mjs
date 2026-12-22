// E54's independent parser sees exactly the frame received by the mounted observer.
import headless from '@xterm/headless'
import {readFileSync} from 'node:fs'
const pkg = new URL('node_modules/@xterm/headless/package.json', import.meta.url)
const results = []
for (const frame of JSON.parse(readFileSync(0, 'utf8'))) {
  const receiver = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  try {
    await new Promise(done => receiver.write(Buffer.from(frame, 'hex'), done))
    const line = receiver.buffer.active.getLine(receiver.buffer.active.viewportY)
    const text = line.translateToString(true)
    const flags = Array.from(text, (_, i) => {
      const cell = line.getCell(i)
      const active = {bold: cell.isBold(), faint: cell.isDim(), italic: cell.isItalic(),
        inverse: cell.isInverse(), strike: cell.isStrikethrough(), overline: cell.isOverline()}
      return Object.keys(active).filter(key => active[key])
    })
    results.push({frame, text, flags})
  } finally { receiver.dispose() }
}
console.log(JSON.stringify({engine: JSON.parse(readFileSync(pkg)).version, results, disposed: results.length}))
