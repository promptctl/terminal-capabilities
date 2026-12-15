import {spawn} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {createInterface} from 'node:readline'
import {once} from 'node:events'
import {capture, digest} from '../chrome.mjs'

const backend = new URL('backend.py', import.meta.url)

async function geometry(page) {
  const proc = spawn('python3', ['-I', fileURLToPath(backend)], {stdio: ['pipe', 'pipe', 'inherit']})
  const exit = once(proc, 'close')
  const stream = createInterface({input: proc.stdout})[Symbol.asyncIterator]()
  const exchange = async event => {
    if (event) proc.stdin.write(JSON.stringify(event) + '\n')
    const {value, done} = await stream.next()
    if (done) throw new Error('PTY exited before responding')
    return JSON.parse(value)
  }
  try {
    const steps = []
    for (const [cols, rows, forward] of [[64, 16, true], [80, 21, false], [80, 21, true]]) {
      const widget = await page.evaluate(async ([cols, rows]) => {
        term.resize(cols, rows)
        await painted()
        const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
        return [term.cols, term.rows, rect.width, rect.height]
      }, [cols, rows])
      const sent = await exchange({widget, forward})
      const answer = await page.evaluate(async data => {
        const replies = []
        const listener = term.onData(reply => replies.push(reply))
        await write(term, new Uint8Array(data))
        listener.dispose()
        return replies.join('')
      }, [...Buffer.from(sent.request, 'hex')])
      const reply = Buffer.from(answer).toString('hex')
      steps.push({widget, forward, sent, reply, receiver: await exchange({reply})})
    }
    proc.stdin.end()
    const cleanup = await exchange()
    const [status] = await exit
    return {steps, cleanup, status}
  } finally {
    if (proc.exitCode === null) proc.kill()
  }
}

await capture(import.meta.url, 'Q13.1', 'M13.5b', null, async page => {
  const frame = '[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\]'
  const environment = await page.evaluate(async () => {
    const permission = {}
    for (const name of ['clipboard-read', 'clipboard-write']) {
      try {
        permission[name] = (await navigator.permissions.query({name})).state
      } catch (error) {
        permission[name] = error.name
      }
    }
    window.targets = []
    window.fresh = () => {
      window.term?.dispose()
      window.term = new Terminal({cols: 80, rows: 21, fontSize: 16})
      term.open(document.body)
    }
    return {process: typeof globalThis.process, require: typeof globalThis.require, permission,
      secure: isSecureContext}
  })
  const cases = []
  for (const history of ['reuse', 'move', 'fresh']) {
    await page.evaluate(() => fresh())
    for (const active of [true, false]) {
      for (const [route, text] of [['direct', frame], ['formatter', frame.replaceAll('\x1b', '^[')],
                                   ['plain', '[there] https://example.org/study']]) {
        if (history === 'fresh') await page.evaluate(() => fresh())
        const widget = await page.evaluate(async ({active, text}) => {
          term.options.linkHandler = {
            activate: (_, uri) => targets.push({uri, accepted: active}),
          }
          await write(term, '\x1b[0m\x1b[H\x1b[2J' + text)
          await painted()
          const rect = document.querySelector('.xterm-screen').getBoundingClientRect()
          return {x: rect.x, y: rect.y, w: rect.width / term.cols, h: rect.height / term.rows,
            text: term.buffer.active.getLine(0).translateToString(true)}
        }, {active, text})
        const clicks = []
        for (const column of [0, widget.text.indexOf('there') + 2, widget.text.lastIndexOf(']'),
                              widget.text.indexOf('https') + 3].slice(0, route === 'plain' ? 4 : 3)) {
          const x = widget.x + (column + .5) * widget.w
          const y = widget.y + .5 * widget.h
          await page.mouse.move(x, y)
          await page.evaluate(() => painted())
          await page.mouse.click(x, y)
          clicks.push([column, await page.evaluate(() => targets.splice(0))])
        }
        cases.push({history, active, route, text, widget, clicks})
        if (history === 'move') {
          await page.mouse.move(widget.x + 10, widget.y + 2.5 * widget.h)
          await page.evaluate(() => painted())
        }
        await page.mouse.move(0, 0)
        await page.evaluate(() => painted())
      }
    }
  }
  const relay = await geometry(page)
  await page.evaluate(() => term.dispose())
  return {backend_sha256: digest(backend), environment, cases, relay}
})
