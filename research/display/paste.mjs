// [LAW:effects-at-boundaries] The real browser terminal produces all reply and paste bytes.
import {chromium} from 'playwright-core'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'

const local = name => fileURLToPath(new URL('node_modules/@xterm/xterm/' + name, import.meta.url))
const browser = await chromium.launch({channel: 'chrome'})
try {
  const page = await browser.newPage()
  await page.route('**/*', route => route.abort())
  await page.addStyleTag({path: local('css/xterm.css')})
  await page.addScriptTag({path: local('lib/xterm.js')})
  console.log(JSON.stringify({chrome: browser.version(), engine: JSON.parse(readFileSync(local('package.json'))).version}))
  for await (const message of createInterface({input: process.stdin})) {
    const result = await page.evaluate(async ({start, bytes, paste, inspect}) => {
      if (start) {
        window.term?.dispose()
        document.body.replaceChildren()
        window.term = new Terminal({cols: 80, rows: 24, allowProposedApi: true})
        term.open(document.body)
      }
      let data = ''
      const sub = term.onData(s => { data += s })
      if (bytes) await new Promise(done => term.write(new Uint8Array(bytes), done))
      if (paste) term.paste(paste)
      sub.dispose()
      const result = {data, enabled: term.modes.bracketedPasteMode, grid: [term.cols, term.rows]}
      // [LAW:verifiable-goals] Look up the destination on the parser side, independently of framing.
      if (inspect) result.rows = Array.from({length: 3}, (_, y) => {
        const line = term.buffer.active.getLine(y)
        const text = line.translateToString(true)
        const links = Array.from(text, (_, i) => {
          const id = line.getCell(i).extended.urlId
          return id ? term._core._oscLinkService.getLinkData(id).uri : null
        })
        return {text, links}
      })
      return result
    }, JSON.parse(message))
    console.log(JSON.stringify(result))
  }
} finally {
  await browser.close()
}
