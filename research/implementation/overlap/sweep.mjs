import {setTimeout as delay} from 'node:timers/promises'
import {digest} from '../../foundations/chrome.mjs'

export const sweepHash = digest(new URL(import.meta.url))

// [LAW:one-source-of-truth] Both hosts see the same gestures and the same order of interventions.
export async function sweep(page, host, order, result) {
  const terminal = page.locator('.xterm-screen:visible')
  const columns = [1,2,3,4,5,6,7]
  let registration = 0
  let cursor = 0
  let box, cols, rows
  const events = async () => {
    const all = await host.events()
    const batch = all.slice(cursor)
    cursor = all.length
    return batch
  }
  const stable = async () => {
    const now = await terminal.boundingBox()
    const grid = await host.grid()
    if (!now || Object.keys(box).some(k => box[k] !== now[k]) ||
        cols !== grid[0] || rows !== grid[1]) throw Error('geometry')
  }
  const move = async (row, col) => page.mouse.move(
    box.x+(col-.5)*box.width/cols, box.y+(row-.5)*box.height/rows)
  async function arm(row, col, stationary = false) {
    await host.arm()
    await stable()
    if (!stationary) {
      await move(5, 1)
      await delay(host.editor ? 75 : 20)
      await move(row, col)
      await delay(host.editor ? 300 : 70)
    }
  }
  async function click(phase, row, column, provider) {
    const started = performance.now()
    const pointer = await page.evaluate(() => !!document.querySelector('.xterm-cursor-pointer'))
    const pending = await events()
    if (host.editor) await page.keyboard.down('Meta')
    try {
      await page.mouse.down()
      await page.mouse.up()
    } finally {
      if (host.editor) await page.keyboard.up('Meta')
    }
    await delay(host.editor ? 450 : 15)
    const received = await events()
    await stable()
    result.actions.push({phase, row, column, registration, provider, pointer, pending, received,
      ms: performance.now()-started})
  }
  for (const fresh of [false, true]) {
    await page.mouse.move(0, 0)
    await host.open()
    await terminal.waitFor({timeout: 9000})
    await delay(host.editor ? 550 : 80)
    box = await terminal.boundingBox()
    ;[cols, rows] = await host.grid()
    if (!box || rows < 5 || cols < 18) throw Error('bounds')
    const painted = await terminal.evaluate(el =>
      [...el.querySelectorAll('.xterm-rows > div')].slice(0, 4).map(d => d.textContent.trimEnd()))
    const crop = await page.screenshot({clip: {x: box.x, y: box.y, width: 7*box.width/cols, height: 4*box.height/rows}})
    result.widgets.push({fresh, box, cols, rows, painted, png: crop.toString('base64')})
    if (!fresh) {
      for (const row of [1,2]) for (const col of columns) {
        await move(5, 1)
        await host.install(order[0], ++registration)
        await arm(row, col)
        await click('prime', row, col, order[0])
        await arm(row, col, true)
        await host.install(order[1], ++registration)
        await stable()
        await click('stationary', row, col, order[1])
      }
    } else await host.install(order[1], ++registration)
    for (const row of [1,2,3,4]) for (const col of columns) {
      await arm(row, col)
      await click(fresh ? 'fresh' : 'moved', row, col, order[1])
    }
    await page.mouse.move(0, 0)
    await host.close()
    result.widgets.at(-1).after = await events()
  }
}
