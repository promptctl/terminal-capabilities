// The live endpoint returns parser emissions to the client, including startup traffic.
import {createInterface} from 'node:readline'
import {Terminal} from '../../display/node_modules/@xterm/headless/lib-headless/xterm-headless.mjs'

const term = new Terminal({cols: 80, rows: 24, allowProposedApi: true})
const replies = []
term.onData(value => replies.push(Buffer.from(value).toString('hex')))

function inspect() {
  const buffer = term.buffer.active
  const labels = []
  for (let row = 0; row < term.rows; row++) {
    const line = buffer.getLine(buffer.viewportY + row)
    const text = line.translateToString(true)
    const col = text.indexOf('[there]END')
    if (col < 0) continue
    const links = []
    for (let i = col; i < col + 7; i++) {
      const id = line.getCell(i).extended.urlId
      links.push(id ? term._core._oscLinkService.getLinkData(id).uri : null)
    }
    labels.push({row, col, links})
  }
  return {labels, size: [term.cols, term.rows], cursor: [buffer.cursorX, buffer.cursorY]}
}

for await (const line of createInterface({input: process.stdin})) {
  const {hex, size, inspectGrid} = JSON.parse(line)
  if (size) term.resize(...size)
  if (hex) await new Promise(done => term.write(Buffer.from(hex, 'hex'), done))
  console.log(JSON.stringify({replies: replies.splice(0), grid: inspectGrid ? inspect() : null}))
}
term.dispose()
