import {createInterface} from 'node:readline'
import {Terminal} from '../../display/node_modules/@xterm/headless/lib-headless/xterm-headless.mjs'

let terminal
let replies = []

function start() {
  terminal?.dispose()
  terminal = new Terminal({cols: 80, rows: 24, allowProposedApi: true})
  replies = []
  terminal.onData(data => replies.push(Buffer.from(data).toString('hex')))
}

function screen() {
  const buffer = terminal.buffer.active
  const rows = []
  for (let i = 0; i < terminal.rows; i++) {
    const line = buffer.getLine(buffer.viewportY + i)
    if (line) rows.push(line.translateToString(true).trimEnd())
  }
  return {
    rows,
    bracketed_paste: terminal.modes.bracketedPasteMode,
    cursor_hidden: terminal._core.coreService.isCursorHidden,
    buffer: buffer.type,
    grid: [terminal.cols, terminal.rows],
  }
}

async function execute(command) {
  if (command.kind === 'start') start()
  if (!terminal) throw new Error('Terminal not started')
  if (command.kind === 'write') {
    await new Promise((resolve, reject) => {
      try { terminal.write(Buffer.from(command.hex, 'hex'), resolve) } catch (error) { reject(error) }
    })
  }
  const result = {...screen(), replies}
  if (command.kind === 'paste') {
    const payload = Buffer.from(command.text, 'hex')
    const framed = terminal.modes.bracketedPasteMode
      ? Buffer.concat([Buffer.from('\x1b[200~'), payload, Buffer.from('\x1b[201~')])
      : payload
    result.encoded = framed.toString('hex')
  }
  replies = []
  return result
}

for await (const line of createInterface({input: process.stdin})) {
  try {
    console.log(JSON.stringify(await execute(JSON.parse(line))))
  } catch (error) {
    console.log(JSON.stringify({error: String(error)}))
  }
}

terminal?.dispose()
