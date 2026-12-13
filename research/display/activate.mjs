// Observe activation in browser xterm.js, with no linkification addon or navigation.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {release} from 'node:os'
import {chromium} from 'playwright-core'
import {frames} from './replay.mjs'

const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const local = name => fileURLToPath(new URL(name, import.meta.url))
const packageVersion = name => JSON.parse(readFileSync(local('node_modules/' + name + '/package.json'))).version
const capture = readFileSync(process.argv[2])
const inputs = frames(JSON.parse(capture))
const browser = await chromium.launch({channel: 'chrome', headless: true})
const record = {
  method: 'M02.1', questions: ['Q02.1', 'Q03.1'], utc: new Date().toISOString(),
  recorder_sha256: sha(readFileSync(local('activate.mjs'))), input_sha256: sha(capture),
  node: process.version, system: process.platform, release: release(), arch: process.arch,
  engine: packageVersion('@xterm/xterm'), playwright: packageVersion('playwright-core'),
  chrome: browser.version(), headless: true, rows: [],
}
try {
  const page = await browser.newPage({viewport: {width: 640, height: 336}, deviceScaleFactor: 2})
  await page.route('**/*', route => route.abort())
  await page.addStyleTag({path: local('node_modules/@xterm/xterm/css/xterm.css')})
  await page.addScriptTag({path: local('node_modules/@xterm/xterm/lib/xterm.js')})
  await page.addStyleTag({content: [
    'body{margin:0;background:#101621;color:#c8d9f5;font:16px monospace}',
    'section{height:55px;display:flex;align-items:center;border-bottom:1px solid #344158}',
    'section>span{padding-left:20px;width:280px} article{height:38px;overflow:hidden;flex:1;display:flex;align-items:flex-start;padding-top:12px}',
  ].join('')})
  for (const {path, bytes} of inputs) {
    const row = await page.evaluate(async ({path, data}) => {
      const block = document.createElement('section')
      const label = document.createElement('span')
      label.textContent = path
      const panel = document.createElement('article')
      block.append(label, panel)
      document.body.append(block)
      window.targets = []
      const terminal = new window.Terminal({
        cols: 80, rows: 24, fontSize: 22, fontFamily: 'monospace', theme: {background: '#101621'},
        linkHandler: {activate: (_, target) => window.targets.push(target)},
      })
      terminal.open(panel)
      await new Promise(done => terminal.write(new Uint8Array(data), done))
      await new Promise(requestAnimationFrame)
      const rect = panel.querySelector('.xterm-screen').getBoundingClientRect()
      return {x: rect.x, y: rect.y, width: rect.width / 80, height: rect.height / 24,
        text: terminal.buffer.active.getLine(0).translateToString(true)}
    }, {path, data: [...bytes]})
    assert.equal(row.text, 'PUC[there]END')
    const activations = []
    for (let column = 3; column <= 9; column++) {
      const x = row.x + (column + 0.5) * row.width
      const y = row.y + row.height / 2
      await page.mouse.move(x, y)
      await page.evaluate(() => new Promise(requestAnimationFrame))
      await page.mouse.click(x, y)
      activations.push(await page.evaluate(() => window.targets.splice(0)))
    }
    assert.deepEqual(activations[0], [], 'opening bracket activated')
    assert.deepEqual(activations.at(-1), [], 'closing bracket activated')
    if (path === 'direct') {
      assert.deepEqual(activations.slice(1, 6), Array(5).fill(['https://example.org']), 'direct control failed')
    }
    record.rows.push({path, text: row.text, clicked: '[there]', activations})
  }
  await page.mouse.move(0, 0)
  await page.evaluate(() => new Promise(requestAnimationFrame))
  record.screenshot_sha256 = sha(await page.screenshot({path: process.argv[3]}))
} finally {
  await browser.close()
}
console.log(JSON.stringify(record, null, 2))
