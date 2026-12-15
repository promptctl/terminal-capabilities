// Observe completed writes on an independent grid, including failure cleanup.
import headless from '@xterm/headless'
import {readFileSync} from 'node:fs'
const results = []
for (const frames of JSON.parse(readFileSync(0, 'utf8'))) {
  const term = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  const steps = []
  try {
    for (const {hex} of frames) {
      await new Promise(done => term.write(Buffer.from(hex, 'hex'), done))
      steps.push({paste: term.modes.bracketedPasteMode,
        rows: [0, 1].map(row => term.buffer.active.getLine(row).translateToString(true))})
    }
  } finally {
    term.dispose()
  }
  results.push(steps)
}
console.log(JSON.stringify(results))
