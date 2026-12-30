// This receiver only sees bytes and pointer activity.
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {join} from 'node:path'

export async function observe(display, trial) {
  const {chromium} = createRequire(join(display, 'package.json'))('playwright-core')
  const xterm = join(display, 'node_modules/@xterm/xterm')
  const browser = await chromium.launch({channel:'chrome', headless:true})
  const errors = []
  const pages = []
  async function receiver() {
    const page = await browser.newPage({viewport:{width:1120,height:630}})
    pages.push(page)
    page.on('pageerror', error => errors.push(error.message))
    await page.route('**/*', route => route.abort())
    await page.addStyleTag({path:join(xterm,'css/xterm.css')})
    await page.addScriptTag({path:join(xterm,'lib/xterm.js')})
    await page.evaluate(() => {
      document.body.style.margin = '0'
      window.incoming = []
      window.clicks = []
      window.term = new Terminal({cols:80,rows:24,allowProposedApi:true,cursorBlink:false,
        linkHandler:{activate:(_,uri)=>window.clicks.push(uri)}})
      term.open(document.body)
      term.onData(bytes=>incoming.push(bytes))
    })
    const paint = () => page.evaluate(() => new Promise(requestAnimationFrame).then(() => new Promise(requestAnimationFrame)))
    async function send(bytes) {
      const observed = await page.evaluate(async bytes => {
        await new Promise(done=>term.write(new Uint8Array(bytes),done))
        return {reply:incoming.splice(0).join(''), grid:[term.cols,term.rows]}
      }, [...bytes])
      await paint()
      return observed
    }
    async function sample(bytes) {
      const {grid, reply} = await send(bytes)
      const text = await page.evaluate(() => {
        const line = term.buffer.active.getLine(0)
        return line.translateToString(true)
      })
      const box = await page.locator('.xterm-screen').boundingBox()
      if (!box || !text.startsWith('[there]END')) throw new Error('Missing painted label')
      const targets = []
      for (const index of [0,1,2,3,4,5,6]) {
        await page.mouse.move(box.x + 4,box.y + box.height * 0.45)
        await paint()
        const x = box.x + (index + .5) * box.width / grid[0]
        const y = box.y + .5 * box.height / grid[1]
        await page.mouse.move(x,y)
        await paint()
        await page.mouse.click(x,y)
        targets.push(await page.evaluate(()=>clicks.splice(0)))
      }
      return {grid,text,targets,reply,hex:Buffer.from(bytes).toString('hex')}
    }
    async function close() {
      await page.evaluate(()=>term.dispose())
      await page.close()
      return page.isClosed()
    }
    return {send,sample,close}
  }

  let result
  try {
    result = await trial(receiver)
  } finally { await browser.close() }
  return {result, chrome:browser.version(), engine:JSON.parse(readFileSync(join(xterm,'package.json'))).version,
    errors, disconnected:!browser.isConnected(), closed:pages.every(page=>page.isClosed())}
}
