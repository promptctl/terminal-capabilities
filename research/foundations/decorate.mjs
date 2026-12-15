import {capture} from './chrome.mjs'

await capture(import.meta.url, 'Q14.1', 'M14.4', null, async page => {
  const cases = []
  for (const pop of [true, false]) {
    await page.evaluate(pop => {
      document.body.innerHTML = '<nav></nav><b></b><output></output><main></main>'
      const tab = document.querySelector('nav')
      const t = window.t = new Terminal({cols: 40, rows: 4, windowOptions: {pushTitle: true, popTitle: pop}})
      t.open(document.querySelector('main'))
      window.titles = []
      t.onTitleChange(value => {
        titles.push(value)
        tab.textContent = value
        document.title = value
      })
      // These are the test host's configured integrations. The widget supplies the parser.
      t.parser.registerOscHandler(6, raw => {
        tab.style.backgroundColor = 'rgb(' + Number(raw.split(';').at(-1)) + ', 0, 0)'
        return true
      })
      t.parser.registerOscHandler(1337, raw => {
        const node = raw.startsWith('SetBadgeFormat=') ? 'b' : 'output'
        document.querySelector(node).textContent = atob(raw.split(node === 'b' ? 'SetBadgeFormat=' : 'SetUserVar=status=')[1])
        return true
      })
    }, pop)
    const rows = []
    const title = name => '\x1b]2;' + name + '\x07'
    const decorate = (red, badge, status) => '\x1b]6;1;bg;red;brightness;' + red + '\x07' +
      '\x1b]1337;SetBadgeFormat=' + Buffer.from(badge).toString('base64') + '\x07' +
      '\x1b]1337;SetUserVar=status=' + Buffer.from(status).toString('base64') + '\x07'
    const initial = title('custom') + decorate(40, 'A', 'ready')
    async function step(name, bytes) {
      const state = await page.evaluate(async bytes => {
        const start = performance.now()
        await write(t, bytes + 'X')
        await painted()
        const tab = document.querySelector('nav')
        return {ms: performance.now() - start, titleEvents: titles.splice(0), tab: tab.innerText,
          colour: getComputedStyle(tab).backgroundColor, badge: document.querySelector('b').innerText,
          status: document.querySelector('output').innerText, text: t.buffer.active.getLine(0).translateToString(true)}
      }, bytes)
      rows.push({name, bytes, ...state, window: await page.title()})
    }
    await step('initial', initial)
    let interrupted = false
    try {
      await step('push', '\x1b[22;2t')
      await step('preview', title('preview') + decorate(140, 'B', 'busy'))
      await step('shell', title('shell'))
      throw new Error('interrupted')
    } catch (e) {
      if (e.message !== 'interrupted') throw e
      interrupted = true
    } finally {
      await step('pop', '\x1b[23;2t')
    }
    await step('reset', title(''))
    await step('restore', initial)
    const disposed = await page.evaluate(() => { t.dispose(); return !document.querySelector('.xterm') })
    cases.push({pop, rows, interrupted, disposed})
  }
  return {cases}
})
